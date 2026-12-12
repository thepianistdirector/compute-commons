'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { evaluate, run, fingerprint } = require('../scripts/review_bound.cjs');
const { preflight } = require('../scripts/review_preflight.cjs');
const models = require('../.github/review-models.json').models;
const author = 'gpt-6.3-astra', opus = 'claude-opus-5-5', neon = 'gemini-4-neon';
const head = 'a'.repeat(40), base = 'b'.repeat(40), target = 'c'.repeat(40);
const binding = {
  repository: 'fixture/project', pr: 7, head_sha: head,
  merge_base_sha: base, target_sha: target, base_ref: 'main',
};
const person = (model, seed) => ({model, effort: 'high', run_sha256: seed.repeat(64)});
const approval = (model, seed) => ({
  ...person(model, seed), author_model: author, round: 3, verdict: 'APPROVE',
  head_sha: head, merge_base_sha: base,
});
function receipt() {
  return {...binding, mode: 'REVIEWED', runtime_verified: true, builder: person(author, '1'),
    approvals: [approval(opus, '2'), approval(neon, '3')]};
}
function fixed() {
  const rounds = [1, 2, 3].map((round, i) => ({
    round, author_model: author, evidence_sha256: 'abc'[i].repeat(64),
    head_sha: 'def'[i].repeat(40), merge_base_sha: base, target_sha: target,
    technical: {...person(opus, '456'[i]), verdict: ['CHANGES','NEEDS_EVIDENCE','APPROVE'][i]},
    supplementary: {...person(author, '789'[i]), verdict: ['FINDINGS','CLEAR','FINDINGS'][i]},
    findings: ['F' + round],
  }));
  return {...receipt(), mode: 'BUILDER_FIXED', approvals: [], rounds,
    corrections: rounds.map((item, i) => ({
      finding: item.findings[0], correction: 'Preserve the original refusal reason',
      before: {head_sha: item.head_sha, command: 'pytest -q', result: 'FAIL',
        log_sha256: 'abc'[i].repeat(64)},
      after: {head_sha: head, command: 'pytest -q', result: 'PASS',
        log_sha256: 'def'[i].repeat(64)},
    }))};
}
function fixture(record = receipt()) {
  const statuses = [], outputs = {}, comparisons = [], failures = [];
  const user = {id: 42, login: 'fixture'};
  const pr = {number: 7, state: 'open', head: {sha: head}, base: {ref: 'main'},
    body: 'Built-by: unrelated\nAPPROVE', user: {login: 'contributor'}};
  const comments = [{user, body: '<!-- review-bound v2 -->\n' + JSON.stringify(record)}];
  const context = {repo: {owner: 'fixture', repo: 'project'}, eventName: 'issue_comment',
    runId: 111, payload: {repository: {owner: user}, issue: {number: 7, pull_request: {}}}};
  const core = {setFailed: x => failures.push(x), setOutput: (k, v) => {outputs[k] = v;}};
  const github = {rest: {
    pulls: {get: async () => ({data: structuredClone(pr)}), list: () => {}},
    issues: {listComments: () => {}},
    repos: {
      getBranch: async () => ({data: {commit: {sha: target}}}),
      compareCommitsWithBasehead: async ({basehead}) => {
        comparisons.push(basehead);
        const [left] = basehead.split('...');
        return {data: {merge_base_commit: {sha: left === target ? base : left}}};
      },
      createCommitStatus: async s => statuses.push(s),
    },
  }};
  github.paginate = async fn => fn === github.rest.pulls.list ? [pr] : comments;
  return {context, github, core, comments, pr, statuses, outputs, failures, comparisons};
}

test('CI completion and comment use the live PR and computed merge base', async () => {
  for (const event of ['issue_comment', 'workflow_run']) {
    const f = fixture();
    f.context.eventName = event;
    f.context.payload.workflow_run = {event:'pull_request', head_sha:head, pull_requests:[]};
    await run(f);
    assert.equal(f.statuses.length, 1);
    assert.equal(f.statuses[0].state, 'success');
    assert.equal(f.statuses[0].sha, head);
    assert.equal(f.statuses[0].context, 'review-bound');
    assert.ok(f.comparisons.includes(target + '...' + head));
  }
});

test('closed PR and stale workflow run never write an unrelated status', async () => {
  const f = fixture();
  f.pr.state = 'closed';
  await run(f);
  f.pr.state = 'open';
  f.context.eventName = 'workflow_run';
  f.context.payload.workflow_run = {event:'pull_request', head_sha:base, pull_requests:[{number:7}]};
  await run(f);
  assert.equal(f.statuses.length, 0);
});

test('untrusted, missing, duplicate and malformed records fail closed', async () => {
  for (const mutate of [
    f => f.comments.splice(0),
    f => {f.comments[0].user = {login:'fixture', id:99};},
    f => f.comments.push(f.comments[0]),
    f => {f.comments[0].body = '<!-- review-bound v2 -->\n{';},
    f => {f.pr.body = f.comments.pop().body;},
    f => {f.comments[0].body = f.comments[0].body.replace('v2', 'v1');},
  ]) {
    const f = fixture();
    mutate(f);
    await run(f);
    assert.equal(f.statuses[0].state, 'failure');
    assert.ok(f.failures.length);
  }
});

test('head movement during validation cannot transfer a success', async () => {
  const f = fixture();
  f.github.paginate = async () => { f.pr.head.sha = base; return f.comments; };
  await run(f);
  assert.equal(f.statuses.filter(x => x.state === 'success').length, 0);
});

test('binding, runtime proofs, independence and strict effort are mandatory', () => {
  for (const mutate of [
    r => {r.pr = 9;}, r => {r.repository='other/project';}, r => {r.base_ref='other';},
    r => {r.head_sha=base;}, r => {r.target_sha=base;}, r => {r.merge_base_sha=target;},
    r => {r.approvals[0].merge_base_sha=target;}, r => {r.approvals[0].head_sha=target;},
    r => {r.runtime_verified=false;}, r => {delete r.builder.effort;},
    r => {r.builder.effort='low';}, r => {r.approvals[1].effort='medium';},
    r => {delete r.approvals[0].run_sha256;}, r => {r.approvals[1].run_sha256=r.builder.run_sha256;},
    r => {r.approvals[1].model='gemini-4-neon-medium';}, r => {r.approvals[0].round=4;},
    r => {r.approvals[0].round='1';}, r => {r.approvals[0].model=author;},
    r => {r.approvals[1].model=opus;}, r => {r.approvals[1].verdict='CLEAR';},
    r => {r.approvals.pop();}, r => {r.mode='WAIVER';},
  ]) {
    const r=receipt(); mutate(r);
    assert.throws(() => evaluate(r, binding, models), String(mutate));
  }
});

test('three rounds preserve real dispositions without crediting self-review', async () => {
  const f = fixture(fixed());
  await run(f);
  assert.equal(f.outputs.evidence, 'BUILDER_FIXED');
  assert.equal(f.statuses[0].state, 'failure');
  assert.ok(f.failures.length);
  const complete = fixture({...fixed(), approvals:receipt().approvals});
  await run(complete);
  assert.equal(complete.outputs.evidence, 'BUILDER_FIXED');
  assert.equal(complete.statuses[0].state, 'success');
  assert.ok(complete.comparisons.includes('f'.repeat(40) + '...' + head));
});

test('incomplete, stale and relabeled builder corrections are refused', () => {
  for (const mutate of [
    r => r.rounds.pop(), r => {r.rounds[0].round=2;}, r => {r.rounds[0].technical.model=author;},
    r => {r.rounds[2].supplementary.verdict='APPROVE';}, r => {r.rounds[0].technical.verdict='CLEAR';},
    r => {r.rounds[2].technical.effort='low';}, r => {r.rounds[0].findings=[];},
    r => {r.rounds[2].head_sha=head;}, r => {delete r.rounds[2].supplementary;},
    r => r.corrections.pop(), r => {r.corrections[1].correction='';},
    r => {r.corrections[1].before.head_sha=head;}, r => {r.corrections[1].after.head_sha=base;},
    r => {r.corrections[0].before.result='PASS';}, r => {r.corrections[1].after.result='FAIL';},
    r => {delete r.corrections[0].after.log_sha256;}, r => {r.corrections[0].before.command=' ';},
  ]) {
    const r=fixed(); mutate(r);
    assert.throws(() => evaluate(r, binding, models), String(mutate));
  }
});

test('a reported prior head must actually precede its successor', async () => {
  const f=fixture({...fixed(), approvals:receipt().approvals});
  f.github.rest.repos.compareCommitsWithBasehead = async () => ({data:{merge_base_commit:{sha:base}}});
  await run(f);
  assert.equal(f.statuses[0].state,'failure');
});

function preflightData() {
  const root = 'repos/fixture/project';
  const responses = {
    [root]: {owner:{id:42},default_branch:'main'},
    user: {id:42},
    [root+'/actions/workflows/review-bound.yml']: {state:'active', id:99},
    [root+'/branches/main']: {commit:{sha:target}},
    [root+'/pulls/7']: {state:'open',head:{sha:head},base:{ref:'main'}},
    [root+'/compare/'+target+'...'+head]: {merge_base_commit:{sha:base}},
    [root+'/commits/'+head+'/status']: {statuses:[{
      creator:{login:'github-actions[bot]'}, context:'review-bound',
      description:'v2 '+fingerprint(binding)+' Awaiting owner receipt',
      target_url:'https://github.com/fixture/project/actions/runs/111',
    }]},
    [root+'/actions/runs/111']: {workflow_id:99,head_sha:target,status:'completed',event:'workflow_run'},
  };
  for (const path of require('../scripts/review_preflight.cjs').files) {
    responses[root+'/contents/'+path+'?ref='+target] = {
      encoding:'base64',content:require('node:fs').readFileSync(path).toString('base64'),
    };
  }
  return responses;
}

test('preflight blocks missing, stale, unsupported or unwritable audit paths', () => {
  const check = (data, ids = [opus,neon]) =>
    preflight(path=>data[path], binding.repository, 7, author, ids);
  assert.deepEqual(check(preflightData()),binding);
  assert.throws(()=>check(preflightData(),[opus,author]));
  assert.throws(()=>check(preflightData(),[opus,'unknown']));
  const root='repos/fixture/project';
  for (const change of [
    d=>{d.user.id=43;},
    d=>{d[root+'/actions/workflows/review-bound.yml'].state='disabled_manually';},
    d=>{d[root+'/contents/scripts/review_bound.cjs?ref='+target].content='';},
    d=>{d[root+'/commits/'+head+'/status'].statuses=[];},
    d=>{d[root+'/compare/'+target+'...'+head].merge_base_commit.sha=head;},
    d=>{d[root+'/actions/runs/111'].workflow_id=9;},
    d=>{d[root+'/actions/runs/111'].head_sha=head;},
  ]) {
    const data=preflightData();
    change(data);
    assert.throws(()=>check(data));
  }
});

test('the final correction retains original authors and distinct round evidence', () => {
  for (const change of [
    r => { r.rounds[0].author_model = neon; },
    r => { delete r.rounds[1].evidence_sha256; },
    r => { r.rounds[1].evidence_sha256 = r.rounds[0].evidence_sha256; },
    r => { r.rounds[0].technical.model = r.rounds[0].supplementary.model; },
  ]) {
    const record = fixed();
    change(record);
    assert.throws(() => evaluate(record, binding, models));
  }
});

test('a current approval cannot follow a moving base or a withdrawn receipt', async () => {
  for (const edit of ['target', 'receipt']) {
    const f = fixture();
    let reads = 0;
    f.github.rest.pulls.get = async () => {
      if (++reads === 2) {
        if (edit === 'receipt') f.comments.splice(0);
        else f.github.rest.repos.getBranch = async () => ({data: {commit: {sha: base}}});
      }
      return {data: f.pr};
    };
    await run(f);
    assert.equal(f.statuses[0].state, 'failure');
  }
});

test('an empty trusted path exposes only a blocking preflight signal', async () => {
  const f = fixture();
  f.comments.splice(0);
  await run(f);
  assert.equal(f.statuses[0].description, 'v2 ' + fingerprint(binding) + ' Awaiting owner receipt');
  assert.equal(f.statuses[0].state, 'failure');
  assert.equal(f.statuses[0].target_url, 'https://github.com/fixture/project/actions/runs/111');
});
