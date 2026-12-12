'use strict';

// Loaded exclusively from the default branch by review-bound.yml.
const { createHash } = require('node:crypto');
const policy = require('../.github/review-models.json').models;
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
  requireThat(['anthropic', 'google', 'openai'].includes(name), 'Unknown model family');
  requireThat(!id.endsWith('-medium'), 'Insufficient effort');
  return name;
}

function independent(models, builder, reviewers) {
  const author = family(models, builder);
  const families = reviewers.map(id => family(models, id));
  requireThat(!families.includes(author), 'Rejected same-family reviewer');
  requireThat(families.length === 2 && new Set(families).size === 2,
    'Two independent reviewer families required');
}

// Canonical order also binds the preflight to this exact live target and PR.
function fingerprint(b) {
  const parts = [b.repository, b.pr, b.base_ref, b.target_sha, b.merge_base_sha, b.head_sha];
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
  requireThat(findings.size && Array.isArray(corrections) && corrections.length === findings.size,
    'Cover every finding exactly once');
  for (const fix of corrections) {
    requireThat(object(fix) && findings.has(fix.finding) && text(fix.correction),
      'Missing or duplicate correction');
    const {before, after} = fix;
    requireThat(object(before) && object(after) && before.head_sha === findings.get(fix.finding) &&
      after.head_sha === record.head_sha && before.result === 'FAIL' && after.result === 'PASS' &&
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
  const builderFamily = actor(record.builder);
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
    requireThat(review.author_model === record.builder.model, 'author_model mismatch');
    requireThat(review.head_sha === binding.head_sha && review.merge_base_sha === binding.merge_base_sha &&
      review.verdict === 'APPROVE' && Number.isInteger(review.round) &&
      review.round >= 1 && review.round <= 3, 'Invalid current-head approval');
  }
  independent(models, record.builder.model, record.approvals.map(r => r.model));
  return {evidence: record.mode, approved: true};
}

function readReceipt(comments, owner, head) {
  requireThat(Number.isSafeInteger(owner.id) && text(owner.login), 'Missing repository owner');
  const matches = [];
  for (const comment of comments) {
    if (comment.user?.id !== owner.id || comment.user.login !== owner.login ||
        typeof comment.body !== 'string' || !comment.body.startsWith(marker)) continue;
    let record;
    try { record = JSON.parse(comment.body.slice(marker.length)); }
    catch { throw new Invalid('Malformed owner receipt'); }
    requireThat(object(record) && sha(record.head_sha), 'Malformed receipt head');
    if (record.head_sha === head) matches.push(record);
  }
  requireThat(matches.length > 0, 'Awaiting owner receipt');
  requireThat(matches.length === 1, 'Duplicate owner receipts');
  return matches[0];
}

async function run({github, context, core}) {
  const repo = context.repo;
  const {repos, issues, pulls} = github.rest;
  const payload = context.payload;
  const ci = context.eventName === 'workflow_run' ? payload.workflow_run : null;
  let numbers;
  if (ci) {
    if (ci.event !== 'pull_request' || !sha(ci.head_sha)) return;
    const linked = ci.pull_requests?.length ? ci.pull_requests :
      (await github.paginate(pulls.list, {...repo, state: 'open', per_page: 100}))
        .filter(p => p.head.sha === ci.head_sha);
    numbers = linked.map(p => p.number);
  } else {
    if (context.eventName !== 'issue_comment' || !payload.issue?.pull_request) return;
    numbers = [payload.issue.number];
  }

  async function mergeBase(left, right) {
    const {data} = await repos.compareCommitsWithBasehead({
      ...repo, basehead: left + '...' + right, per_page: 1,
    });
    const result = data.merge_base_commit?.sha;
    requireThat(sha(result), 'Missing merge base');
    return result;
  }

  for (const number of new Set(numbers)) {
    const get = async () => (await pulls.get({...repo, pull_number: number})).data;
    const tip = async branch => (await repos.getBranch({...repo, branch})).data.commit.sha;
    const pr = await get();
    if (pr.state !== 'open' || (ci && ci.head_sha !== pr.head.sha)) continue;
    const head = pr.head.sha;
    const branch = pr.base.ref;
    let target, key = '', result, reason, snapshot;
    const list = () => github.paginate(issues.listComments,
      {...repo, issue_number: number, per_page: 100});
    try {
      target = await tip(branch);
      requireThat(sha(head) && sha(target), 'Invalid live revision');
      const binding = {repository: repo.owner + '/' + repo.repo, pr: number, base_ref: branch,
        target_sha: target, merge_base_sha: await mergeBase(target, head), head_sha: head};
      const comments = await list();
      key = fingerprint(binding);
      const record = readReceipt(comments, payload.repository.owner, head);
      snapshot = JSON.stringify(record);
      result = evaluate(record, binding, policy);
      if (result.evidence === 'BUILDER_FIXED') {
        for (const [index, row] of record.rounds.entries()) {
          const next = record.rounds[index + 1]?.head_sha ?? head;
          requireThat(await mergeBase(row.target_sha, row.head_sha) === row.merge_base_sha &&
            (next === row.head_sha || await mergeBase(row.head_sha, next) === row.head_sha),
            'Invalid review ancestry');
        }
      }
      if (!result.approved) reason = 'BUILDER_FIXED recorded. Independent approvals required';
    } catch (error) {
      result = null;
      reason = error instanceof Invalid ? error.message : 'Evidence lookup failed';
    }
    const current = await get();
    if (current.state !== 'open' || current.head.sha !== head) continue;
    if (result) {
      try {
        const latest = readReceipt(await list(), payload.repository.owner, head);
        requireThat(JSON.stringify(latest) === snapshot, 'Owner record changed');
      } catch {
        result = null;
        reason = 'Owner receipt changed during verification';
      }
    }
    if (current.base.ref !== branch || (target && await tip(branch) !== target)) {
      result = null;
      reason = 'Target changed during verification';
      key = '';
    }
    const approved = result?.approved === true;
    core.setOutput('evidence', result?.evidence ?? 'INCOMPLETE');
    await repos.createCommitStatus({...repo, sha: head, context: 'review-bound',
      state: approved ? 'success' : 'failure',
      description: ('v2 ' + key + ' ' + (reason || 'Two independent current-head approvals')).slice(0,140),
      target_url: 'https://github.com/' + repo.owner + '/' + repo.repo + '/actions/runs/' + context.runId});
    if (!approved) core.setFailed(reason);
  }
}

module.exports = {evaluate, fingerprint, independent, readReceipt, run};
