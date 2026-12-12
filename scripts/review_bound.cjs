'use strict';

// Loaded exclusively from the default branch by review-bound.yml.
const { createHash } = require('node:crypto');
const registry = require('../.github/review-models.json');
const policy = registry.models;
const archivedMarker = '<!-- review-bound v1 -->';
const high = x => x === 'high' || x === 'xhigh';
const positive = x => Number.isSafeInteger(x) && x > 0;
const marker = '<!-- review-bound v2 -->';
const sha = x => typeof x === 'string' && /^[a-f0-9]{40}$/.test(x);
const digest = x => typeof x === 'string' && /^[a-f0-9]{64}$/.test(x);
const text = x => typeof x === 'string' && x.trim().length > 0;
const object = x => x !== null && typeof x === 'object' && !Array.isArray(x);

class Invalid extends Error {}
function requireThat(ok, reason) {
  if (!ok) throw new Invalid(reason);
}

function family(models, id) {
  requireThat(typeof id === 'string' && Object.hasOwn(models, id), 'Unknown model ID');
  const name = models[id];
  requireThat(name !== 'openai' || id === 'gpt-6.3-astra', 'Unsupported OpenAI identity');
  requireThat(['anthropic', 'google', 'openai'].includes(name), 'Unknown model family');
  requireThat(!id.endsWith('-medium'), 'Insufficient effort');
  return name;
}

function independent(models, builder, reviewers) {
  const author = builder === 'external' ? builder : family(models, builder);
  const families = reviewers.map(id => family(models, id));
  requireThat(!families.includes(author), 'Rejected same-family reviewer');
  requireThat(families.length === 2 && new Set(families).size === 2,
    'Two independent reviewer families required');
}

// Canonical order also binds the preflight to this exact live target and PR.
function fingerprint(b) {
  const parts = [b.repository, b.pr, b.base_ref, b.target_sha, b.merge_base_sha, b.head_sha, b.pr_body_sha256];
  return createHash('sha256').update(JSON.stringify(parts)).digest('hex').slice(0, 24);
}

function checkHistory(record, actor, builderFamily) {
  const {rounds, corrections} = record;
  requireThat(Array.isArray(rounds) && rounds.length === 3, 'Exactly three rounds required');
  const findings = new Map();
  const evidence = new Set();
  for (const [index, row] of rounds.entries()) {
    requireThat(object(row) && row.round === index + 1 && sha(row.head_sha) &&
      sha(row.merge_base_sha) && sha(row.target_sha) && row.head_sha !== record.head_sha,
      'Invalid prior revision');
    requireThat(row.author_model === record.builder.model && digest(row.evidence_sha256) &&
      !evidence.has(row.evidence_sha256), 'Missing attribution or round evidence');
    evidence.add(row.evidence_sha256);
    requireThat(actor(row.technical) !== builderFamily, 'Rejected same-family technical review');
    actor(row.supplementary);
    requireThat(row.supplementary.model !== row.technical.model, 'Duplicate review actor');
    requireThat(['APPROVE', 'CHANGES', 'NEEDS_EVIDENCE'].includes(row.technical.verdict) &&
      ['CLEAR', 'FINDINGS', 'UNVERIFIED'].includes(row.supplementary.verdict),
      'Preserve original verdicts by role');
    requireThat(Array.isArray(row.findings) && row.findings.every(text), 'Missing findings');
    if (row.technical.verdict !== 'APPROVE' || row.supplementary.verdict !== 'CLEAR') {
      requireThat(row.findings.length, 'A finding or evidence gap must be recorded');
    }
    // A repeated finding must have evidence from its latest reviewed occurrence.
    for (const finding of row.findings) findings.set(finding, row.head_sha);
  }
  verifyCorrections(findings, corrections, record.head_sha);
}

function verifyCorrections(findings, corrections, head) {
  requireThat(findings.size && Array.isArray(corrections) && corrections.length === findings.size,
    'Cover every finding exactly once');
  for (const fix of corrections) {
    requireThat(object(fix) && findings.has(fix.finding) && text(fix.correction),
      'Missing or duplicate correction');
    const {before, after} = fix;
    requireThat(object(before) && object(after) && before.head_sha === findings.get(fix.finding) &&
      after.head_sha === head && before.result === 'FAIL' && after.result === 'PASS' &&
      text(before.command) && before.command === after.command && digest(before.log_sha256) &&
      digest(after.log_sha256) && before.log_sha256 !== after.log_sha256, 'Invalid before/after proof');
    findings.delete(fix.finding);
  }
}

function evaluate(record, binding, models) {
  requireThat(object(record) && Object.keys(binding).every(k => record[k] === binding[k]),
    'Stale or mismatched receipt');
  requireThat(record.runtime_verified === true, 'Owner runtime verification required');
  const runs = new Set();
  function actor(person) {
    requireThat(object(person) && ['high', 'xhigh'].includes(person.effort) &&
      digest(person.run_sha256) && !runs.has(person.run_sha256), 'Missing or reused runtime proof');
    runs.add(person.run_sha256);
    return family(models, person.model);
  }
  let builderFamily;
  if (record.builder?.model === 'external') {
    requireThat(record.builder.effort === undefined && digest(record.builder.run_sha256) &&
      record.mode === 'REVIEWED', 'Invalid external attribution');
    runs.add(record.builder.run_sha256);
    builderFamily = 'external';
  } else builderFamily = actor(record.builder);
  requireThat(Array.isArray(record.approvals), 'Missing approvals field');
  if (record.mode === 'BUILDER_FIXED') {
    checkHistory(record, actor, builderFamily);
    if (!record.approvals.length) return {evidence: record.mode, approved: false};
  } else {
    requireThat(record.mode === 'REVIEWED' && !('rounds' in record) && !('corrections' in record),
      'Invalid review route');
  }
  for (const review of record.approvals) {
    actor(review);
    requireThat(review.findings === undefined || (Array.isArray(review.findings) &&
      !review.findings.length), 'Unresolved approval findings');
    requireThat(review.author_model === record.builder.model, 'author_model mismatch');
    requireThat(review.head_sha === binding.head_sha && review.merge_base_sha === binding.merge_base_sha &&
      review.verdict === 'APPROVE' && Number.isInteger(review.round) &&
      review.round >= 1 && review.round <= 3, 'Invalid current-head approval');
  }
  independent(models, record.builder.model, record.approvals.map(r => r.model));
  return {evidence: record.mode, approved: true};
}

// A declaration constrains an owner attestation. It never supplies one.
function declaration(pr, ownerId) {
  const body = pr.body ?? '';
  const lines = body.split(/\r?\n/).map(line => line.trim());
  const fields = key => lines.filter(line => line.startsWith(key)).map(line => line.slice(key.length).trim());
  const names = fields('Built-by:');
  const efforts = fields('Built-by-effort:');
  const hash = createHash('sha256').update(body).digest('hex');
  requireThat(positive(pr.user?.id), 'Missing PR author');
  if (!names.length && !efforts.length && pr.user.id !== ownerId) {
    return {model:'external', hash};
  }
  requireThat(names.length === 1 && efforts.length === 1 && high(efforts[0]),
    'Missing or conflicting author identity or effort');
  family(policy, names[0]);
  return {model:names[0], effort:efforts[0], hash};
}

// JSON.parse keeps the last value of a repeated key. In valid JSON each
// colon outside strings introduces one property. A lower parsed count means
// a field disappeared, even if its spelling used a Unicode escape.
function parseRecord(source) {
  let fields = 0;
  const record = JSON.parse(source, (_, value) => {
    if (object(value)) fields += Object.keys(value).length;
    return value;
  });
  const structural = source.replace(/"(?:[^"\\]|\\.)*"/g, '');
  requireThat(fields === (structural.match(/:/g) || []).length, 'Duplicate record key');
  return record;
}

function ownerRecords(comments, owner) {
  const records = [];
  for (const c of comments) {
    if (c.user?.id !== owner.id || c.user.login !== owner.login) continue;
    const body = c.body?.trimStart();
    if (!body?.startsWith('<!-- review-bound')) continue;
    requireThat(positive(c.id) && c.id > (records.at(-1)?.id ?? 0) &&
      Number.isFinite(Date.parse(c.created_at)) && c.created_at === c.updated_at,
      'Expected unedited owner comments in order');
    const ordinary = body.startsWith(marker);
    const block = body.slice(archivedMarker.length).trim().match(/^```json\s+([\s\S]+?)\s*```$/);
    requireThat(ordinary || (body.startsWith(archivedMarker) && block), 'Invalid owner record format');
    let record;
    try { record = parseRecord(ordinary ? body.slice(marker.length) : block[1]); }
    catch { throw new Invalid('Malformed owner receipt'); }
    requireThat(object(record) && sha(record.head_sha), 'Malformed receipt head');
    records.push({id:c.id, ordinary, record, body:c.body, created:c.created_at});
  }
  return records;
}

function readReceipt(records, binding, author) {
  const current = records.filter(r => r.record.head_sha === binding.head_sha);
  requireThat(current.length, 'Awaiting owner receipt');
  requireThat(current.length === 1 && current[0].ordinary && current[0] === records.at(-1),
    'Duplicate or superseded owner receipt');
  const record = current[0].record;
  requireThat(record.builder?.model === author.model && record.builder.effort === author.effort,
    'Builder differs from declaration');
  return record;
}

// The only archived correction. These earlier dispositions belong to the
// retained three-round history, not to a new review or a candidate declaration.
const prior21 = [
  ['cbfbed60eccb4613fa6e05af00426a45d42fffc1', 'CHANGES', 'FINDINGS'],
  ['3e36ede3bfe61c571ab8ccc5da306f87365717fb', 'NEEDS_EVIDENCE', 'FINDINGS'],
];

async function verifiedCI(final, binding, github, repo) {
  const {head_sha:head, repository, pr} = binding;
  requireThat(text(final.checks) && positive(final.check_run_id), 'Missing CI receipt');
  const commit = (await github.rest.repos.getCommit({...repo, ref:head})).data;
  requireThat(commit.sha === head && commit.parents.length === 1 &&
    commit.parents[0].sha === final.reviewed_parent, 'Expected a single reviewed parent');
  const run = (await github.rest.actions.getWorkflowRun({...repo, run_id:final.check_run_id})).data;
  requireThat(run.id === final.check_run_id && run.status === 'completed' && run.conclusion === 'success' &&
    run.event === 'pull_request' && run.path === '.github/workflows/ci.yml' &&
    run.repository?.full_name === repository && run.head_repository?.full_name === repository &&
    run.head_sha === head && run.pull_requests.some(p => p.number === pr && p.head?.sha === head),
    'Missing successful repository CI on this candidate');
}

async function historical(records, binding, author, github, repo, mergeBase) {
  const archive = registry.groupedReviews;
  const {repository,pr,head_sha:head,merge_base_sha:base,target_sha:target} = binding;
  const pin = archive?.pulls?.[pr];
  const final = records.at(-1).record;
  const astra = 'gpt-6.3-astra', opus = 'claude-opus-5-5';
  requireThat(pr !== 34 && archive?.repository === repository && pin?.candidate === head &&
    pin.base === base && pin.round === 3 && pin.opus === 'APPROVE' &&
    author.model === astra && family(policy, astra) === 'openai' && family(policy, opus) === 'anthropic',
    'Outside the verified archive');
  requireThat(final.mode === 'neon-quota-outage' && final.repo === repository &&
    final.pull_number === pr && final.target_sha === target && final.head_sha === head &&
    final.round === pin.round && final.reviewer_model === undefined && final.runtime_verified === true &&
    digest(final.builder_run_sha256) && digest(archive.quotaEvidence) &&
    final.quota_evidence_sha256 === archive.quotaEvidence && digest(pin.digest),
    'Unbound historical attestation');
  const fixed = pin.reviewed !== head;
  const steps = fixed ? final.rounds : [final];
  const expected = fixed ? [...prior21] : [];
  expected.push([pin.reviewed,pin.opus,pin.astra]);
  requireThat(fixed ? pr === 21 && pin.astra === 'FINDINGS' && final.kind === 'builder_correction' &&
    final.verdict === 'BUILDER_FIXED' && final.reviewed_parent === pin.reviewed :
    pin.astra === 'CLEAR' && final.kind === 'grouped_review' && final.verdict === 'RECORDED' &&
    final.rounds === undefined && final.fixes === undefined, 'Wrong archived outcome');

  // Require the entire marked owner transcript. An intervening objection, even
  // between technical and supplementary results, cannot be skipped by ID.
  requireThat(Array.isArray(steps) && steps.length === expected.length &&
    records.length === 2 * steps.length + 1, 'Incomplete or superseded transcript');
  for (const {ordinary,record:r} of records) {
    requireThat(!ordinary && r.author_model === astra && r.author_effort === author.effort &&
      r.pr_body_sha256 === author.hash && r.base_sha === base && r.evidence_sha256 === pin.digest,
      'Wrong historical binding');
  }
  const sources = new Set([pin.digest, archive.quotaEvidence, final.builder_run_sha256]);
  requireThat(sources.size === 3, 'Repeated evidence');
  const findings = new Map();
  for (const [i,step] of steps.entries()) {
    const [reviewed,technical,supplementary] = expected[i];
    const round = fixed ? i+1 : 3;
    requireThat(step.round === round && step.head_sha === reviewed && step.base_sha === base,
      'Unverified historical round');
    for (const [offset,role,model,verdict] of [
      [0,'technical',opus,technical], [1,'supplementary',astra,supplementary],
    ]) {
      const {id,record:r} = records[2*i+offset];
      const source = archive.sources?.[round]?.[offset ? 'astra' : 'opus'];
      requireThat(step[role] === id && r.reviewer_model === model && high(r.effort) &&
        r.head_sha === reviewed && r.round === round && r.verdict === verdict &&
        digest(source) && r.review_id === source && !sources.has(source),
        'Invalid original verdict or source');
      sources.add(source);
      const clean = verdict === 'CLEAR' || verdict === 'APPROVE';
      requireThat(Array.isArray(r.findings) && r.findings.every(text) &&
        new Set(r.findings).size === r.findings.length && (r.findings.length === 0) === clean,
        'Inconsistent historical findings');
      for (const finding of r.findings) findings.set(finding, reviewed);
    }
    if (fixed) {
      const next = steps[i+1]?.head_sha ?? head;
      requireThat(await mergeBase(target, reviewed) === base &&
        await mergeBase(reviewed, next) === reviewed, 'Mismatched review ancestry');
    }
  }
  if (fixed) {
    requireThat(Array.isArray(final.fixes), 'Missing correction details');
    verifyCorrections(findings, final.fixes.map(fix => {
      requireThat(text(fix.finding) && text(fix.test) && fix.test === fix.before?.command,
        'Missing regression or finding detail');
      return {...fix, finding:fix.id};
    }), head);
    await verifiedCI(final, binding, github, repo);
  }
  return {approved:true,evidence:fixed ? 'BUILDER_FIXED' : 'GROUPED_REVIEW',
    description:fixed ? 'Verified archived correction and CI' : 'Archived Opus approval and supplemental Astra CLEAR'};
}

// A branch event is a wake-up signal only. Resolve the live PR and branch
// again for every candidate, including stacked PRs whose head did not move.
async function run({github,context,core}) {
  const {repo,payload,eventName} = context;
  const {pulls} = github.rest;
  const open = () => github.paginate(pulls.list,{...repo,state:'open',per_page:100});
  const ci = eventName === 'workflow_run' ? payload.workflow_run : null;
  const sweep = eventName === 'schedule';
  const numbers = new Set();
  let branch;
  if (ci) {
    if (!['push','pull_request'].includes(ci.event) || !sha(ci.head_sha)) return;
    if (ci.head_repository?.full_name === repo.owner+'/'+repo.repo && text(ci.head_branch)) {
      branch = ci.head_branch;
    }
  } else if (eventName === 'issue_comment' && payload.issue?.pull_request) {
    numbers.add(payload.issue.number);
  } else if (!sweep) return;

  const matches = pr => sweep || (branch && pr.base.ref === branch) ||
    (ci?.event === 'pull_request' && pr.head.sha === ci.head_sha);
  if (ci || sweep) {
    for (const pr of await open()) if (matches(pr)) numbers.add(pr.number);
  }
  for (const number of numbers) {
    if (!positive(number)) continue;
    try {
      await verifyOne({github,context,core,number,open,matches,sweep});
    } catch {
      // A failed lookup or status write for one PR must not skip its siblings.
      core.setFailed('Could not complete review verification for PR #' + number);
    }
  }
}

const marked = body => typeof body === 'string' && body.trimStart().startsWith('<!-- review-bound');
const byOwner = (c, owner) => c.user?.id === owner.id && c.user.login === owner.login;

// GitHub can deliver a deletion or edit after the objection has already
// disappeared from listComments. Inspect its original text only for a veto.
function lostRecord(context, owner, comments = []) {
  if (context.eventName !== 'issue_comment') return false;
  const {action,comment,changes} = context.payload;
  if (!comment || !byOwner(comment,owner)) return false;
  if (action === 'edited') {
    const prior = changes?.body?.from;
    return typeof prior !== 'string' || marked(prior) || marked(comment.body);
  }
  if (action === 'deleted') return typeof comment.body !== 'string' || marked(comment.body);
  return marked(comment.body) && !comments.some(c => c.id === comment.id && c.body === comment.body);
}

// Status history is a veto, never a source of votes. Retain a digest of
// each observed prefix so even malformed objections cannot silently vanish.
// Extra records may extend the prefix (e.g. a three-comment historical pair).
function seal(number, comments) {
  const digest = createHash('sha256');
  for (const c of comments) digest.update(JSON.stringify([c.id,c.created_at,c.updated_at,c.body]));
  return 'v2 #' + number + '/' + comments.length + '/' + digest.digest('base64url');
}

function checkContinuity(history, number, comments) {
  const prefix = 'v2 #' + number + '/';
  const checked = new Set();
  for (const status of history) {
    const description = status.description;
    if (!description?.startsWith(prefix)) continue;
    const token = description.split(' ',2)[1];
    if (checked.has(token)) continue;
    const count = Number(token.split('/')[1]);
    requireThat(positive(count) && count <= comments.length &&
      description.startsWith(seal(number,comments.slice(0,count))+' '),
      'Owner evidence was revoked or changed');
    checked.add(token);
  }
}

async function verifyOne({github,context,core,number,open,matches,sweep}) {
  const {repo,payload} = context;
  const {repos, issues, pulls} = github.rest;
  const {owner, default_branch:main} = payload.repository;
  const repository = repo.owner + '/' + repo.repo;
  const get = async () => (await pulls.get({...repo,pull_number:number})).data;
  const tip = async branch => (await repos.getBranch({...repo,branch})).data.commit.sha;
  const list = async () => (await github.paginate(issues.listComments,
    {...repo,issue_number:number,per_page:100})).filter(c => byOwner(c,owner) && marked(c.body));
  async function mergeBase(left,right) {
    requireThat(sha(left) && sha(right), 'Invalid live revision');
    const {data} = await repos.compareCommitsWithBasehead({
      ...repo,basehead:left+'...'+right,per_page:1,
    });
    const base = data.merge_base_commit?.sha;
    requireThat(sha(base), 'Missing merge base');
    return base;
  }

  const pr = await get();
  const head = pr.head.sha, branch = pr.base.ref;
  if (pr.state !== 'open' || pr.merged || !sha(head) ||
      (context.eventName === 'workflow_run' && !matches(pr))) return;
  const history = async () => {
    const statuses = await github.paginate(repos.listCommitStatusesForRef,
      {...repo,ref:head,per_page:100});
    return statuses.filter(s => s.context === 'review-bound' && s.creator?.login === 'github-actions[bot]');
  };
  // A delivered removal remains blocking even if subsequent reads fail.
  let revoked = lostRecord(context,owner);
  let key = '', result, reason, target, transcript;
  try {
    requireThat(positive(owner.id) && owner.login === repo.owner && pr.number === number &&
      pr.base.repo?.full_name === repository && sha(context.sha) && await tip(main) === context.sha,
      'Untrusted policy or repository');
    if (sweep && (await history())[0]?.state !== 'success') return;
    transcript = await list();
    revoked = lostRecord(context,owner,transcript);
    requireThat(!revoked, 'Owner evidence was removed or edited');
    const author = declaration(pr, owner.id);
    target = await tip(branch);
    const binding = {repository, pr:number, base_ref:branch, head_sha:head,
      target_sha:target, merge_base_sha:await mergeBase(target,head), pr_body_sha256:author.hash};
    key = fingerprint(binding);
    const records = ownerRecords(transcript,owner);
    if (records.at(-1)?.record.mode === 'neon-quota-outage') {
      requireThat(pr.user.id === owner.id && pr.head.repo?.full_name === repository,
        'Historical author or repository mismatch');
      result = await historical(records,binding,author,github,repo,mergeBase);
    } else {
      const record = readReceipt(records,binding,author);
      result = evaluate(record,binding,policy);
      if (result.evidence === 'BUILDER_FIXED') {
        for (const [index,row] of record.rounds.entries()) {
          const next = record.rounds[index+1]?.head_sha ?? head;
          requireThat(await mergeBase(row.target_sha,row.head_sha) === row.merge_base_sha &&
            (next === row.head_sha || await mergeBase(row.head_sha,next) === row.head_sha),
            'Invalid review ancestry');
        }
      }
      if (!result.approved) reason = 'BUILDER_FIXED recorded. Independent approvals required';
    }
  } catch (error) {
    result = null;
    reason = error instanceof Invalid ? error.message : 'Evidence lookup failed';
  }

  const current = await get();
  if (current.state !== 'open' || current.merged || current.head.sha !== head) return;
  try {
    requireThat(current.body === pr.body && current.user?.id === pr.user?.id &&
      current.base.ref === branch && current.base.repo?.full_name === repository &&
      current.head.repo?.full_name === pr.head.repo?.full_name, 'PR changed during verification');
    if (target) {
      const candidates = (await open()).filter(p => p.head.sha === head);
      requireThat(candidates.length === 1 && candidates[0].number === number &&
        await tip(main) === context.sha && await tip(branch) === target,
        'Ambiguous candidate or moving target');
      const latest = await list();
      if (seal(number,transcript) !== seal(number,latest)) {
        // A new record gets its own check. A lost or edited one stays blocked.
        revoked = seal(number,transcript) !== seal(number,latest.slice(0,transcript.length));
        throw new Invalid('Owner records changed during verification');
      }
      checkContinuity(await history(),number,transcript);
    }
  } catch {
    key = '';
    result = null;
    reason = 'Could not confirm unchanged PR, target, policy and owner records';
  }
  const approved = result?.approved === true;
  // A scheduled backstop can only invalidate an existing success.
  if (sweep && approved) return;
  core.setOutput('evidence',result?.evidence ?? 'INCOMPLETE');
  const description = reason || result?.description || 'Two independent current-head approvals';
  // Keep the exact preflight signal on a fresh head with only older receipts.
  const pending = reason === 'Awaiting owner receipt' &&
    transcript.every(c => c.body.trimStart().startsWith(marker));
  const tag = revoked ? 'v2 #'+number+'/revoked' :
    transcript?.length && !pending ? seal(number,transcript) : 'v2';
  await repos.createCommitStatus({...repo,sha:head,context:'review-bound',
    state:approved ? 'success' : 'failure',
    description:(tag + ' ' + key + ' ' + description).slice(0,140),
    target_url:'https://github.com/' + repository + '/actions/runs/' + context.runId});
  if (!approved) core.setFailed(reason);
}

module.exports = {declaration, evaluate, fingerprint, independent, readReceipt, run};
