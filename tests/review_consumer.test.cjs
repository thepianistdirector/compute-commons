'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { evaluate, run, fingerprint } = require('../scripts/review_bound.cjs');
const { preflight } = require('../scripts/review_preflight.cjs');
const models = require('../.github/review-models.json').models;
const author = 'gpt-6.3-astra', opus = 'claude-opus-5-5', neon = 'gemini-4-neon';
const head = 'a'.repeat(40), base = 'b'.repeat(40), target = 'c'.repeat(40);
const body = 'Built-by: ' + author + '\nBuilt-by-effort: high';
const hash = s => require('node:crypto').createHash('sha256').update(s).digest('hex');
const timestamp = '2026-12-12T00:00:00Z';
const binding = {
  pr_body_sha256: hash(body),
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
  const pr = {number: 7, state: 'open', head: {sha: head}, base: {ref: 'main', repo: {full_name: binding.repository}},
    body, user};
  const comments = [{user, id:1, created_at:timestamp, updated_at:timestamp, body: '<!-- review-bound v2 -->\n' + JSON.stringify(record)}];
  const context = {repo: {owner: 'fixture', repo: 'project'}, eventName: 'issue_comment',
    runId: 111, sha:target, payload: {repository: {default_branch:'main',owner: user}, issue: {number: 7, pull_request: {}}}};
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
      listCommitStatusesForRef: () => {},
      createCommitStatus: async s => statuses.push(s),
    },
  }};
  github.paginate = async (fn,params) => {
    if (fn === github.rest.pulls.list) return [pr];
    if (fn === github.rest.issues.listComments) return comments;
    if (fn === github.rest.repos.listCommitStatusesForRef) {
      assert.equal(params.ref,pr.head.sha);
      assert.equal(params.per_page,100);
      return statuses.slice().reverse().map(s => ({...s,creator:{login:'github-actions[bot]'}}));
    }
    throw Error('Unexpected GitHub request');
  };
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
    [root]: {permissions:{push:true},owner:{id:42},default_branch:'main'},
    user: {id:42},
    [root+'/actions/workflows/review-bound.yml']: {state:'active', id:99, path:'.github/workflows/review-bound.yml'},
    [root+'/branches/main']: {commit:{sha:target}},
    [root+'/pulls/7']: fixture().pr,
    [root+'/issues/7/comments?per_page=1']: [],
    [root+'/compare/'+target+'...'+head]: {merge_base_commit:{sha:base}},
    [root+'/commits/'+head+'/status']: {statuses:[{
      state:'failure', creator:{login:'github-actions[bot]'}, context:'review-bound',
      description:'v2 '+fingerprint(binding)+' Awaiting owner receipt',
      target_url:'https://github.com/fixture/project/actions/runs/111',
    }]},
    [root+'/actions/runs/111']: {workflow_id:99,head_sha:target,status:'completed',event:'workflow_run',
      path:'.github/workflows/review-bound.yml',conclusion:'failure',id:111},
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
    preflight(path=>data[path], binding.repository, 7, author+'@high', ids.map(id=>id+'@high'));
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

test('owner receipts bind the live description, immutable reader, author and unique head', async () => {
  for (const change of [
    f => { f.pr.body += ' '; },
    f => { f.context.sha = head; },
    f => { f.pr.base.repo.full_name = 'other/repo'; },
    f => { f.context.payload.repository.owner.login = 'other'; },
    f => { f.comments[0].updated_at = '2026-12-12T00:00:05Z'; },
    f => { f.github.paginate = async fn => fn === f.github.rest.pulls.list ?
      [f.pr, {...f.pr, number: 9}] : f.comments; },
    f => { f.comments.push({...f.comments[0], id:2, body:'<!-- review-bound v1 -->\n{}'}); },
  ]) {
    const f = fixture();
    change(f);
    await run(f);
    assert.deepEqual(f.statuses.map(s=>s.state), ['failure'], String(change));
  }
});

test('preflight checks effort, receipt access, live description and the exact status producer', () => {
  const root = 'repos/fixture/project';
  const check = (d, builder=author+'@high', reviewers=[opus+'@high',neon+'@xhigh']) =>
    preflight(path=>d[path],binding.repository,7,builder,reviewers);
  for (const change of [
    d=>{d[root].permissions.push=false;},
    d=>{d[root+'/issues/7/comments?per_page=1']=null;},
    d=>{d[root+'/pulls/7'].body+=' ';},
    d=>{d[root+'/pulls/7'].locked=true;},
    d=>{d[root+'/actions/runs/111'].path='.github/workflows/ci.yml';},
    d=>{d[root+'/actions/runs/111'].conclusion='startup_failure';},
  ]) {
    const d=preflightData();
    change(d);
    assert.throws(()=>check(d));
  }
  for (const id of [author,author+'@low',author+'@xhigh','external','gpt-6.2-astra@high']) {
    assert.throws(()=>check(preflightData(),id));
  }
  assert.throws(()=>check(preflightData(),author+'@high',[opus+'@high',neon+'-medium@high']));
});

test('only an undeclared external contributor can use external with two independent reviews', async () => {
  const r = receipt();
  r.builder = {model:'external',run_sha256:'1'.repeat(64)};
  r.pr_body_sha256 = hash('External patch');
  for (const item of r.approvals) item.author_model = 'external';
  for (const [id,state] of [[64,'success'],[42,'failure']]) {
    const f=fixture(r);
    f.pr.user={id};
    f.pr.body='External patch';
    await run(f);
    assert.equal(f.statuses[0].state,state);
  }
});

// In-memory GitHub responses only. Synthetic findings and logs are never published.
function historical(number=22) {
  const f=fixture();
  const pins=require('../.github/review-models.json').groupedReviews;
  const p=pins.pulls[number];
  const project=pins.repository;
  const [owner,repo]=project.split('/');
  f.context.repo={owner,repo};
  f.context.payload.repository.owner.login=owner;
  f.context.payload.issue.number=f.pr.number=number;
  f.pr.base.repo.full_name=project;
  f.pr.head={sha:p.candidate,repo:{full_name:project}};
  const fixed=number===21;
  const history=fixed ? ['cbfbed60eccb4613fa6e05af00426a45d42fffc1',
    '3e36ede3bfe61c571ab8ccc5da306f87365717fb',p.reviewed] : [p.reviewed];
  const common={author_model:author,author_effort:'high',pr_body_sha256:hash(body),
    base_sha:p.base,evidence_sha256:p.digest};
  const finish={...common,repo:project,pull_number:number,head_sha:p.candidate,target_sha:target,
    quota_evidence_sha256:pins.quotaEvidence,round:3,mode:'neon-quota-outage',
    kind:'grouped_review',verdict:'RECORDED',technical:10,supplementary:20,
    runtime_verified:true,builder_run_sha256:hash('synthetic builder')};
  const rows=[], rounds=[], fixes=[];
  history.forEach((h,i)=>{
    const round=fixed?i+1:3;
    const pair={...common,round,head_sha:h,effort:'high'};
    rounds.push({round,head_sha:h,base_sha:p.base,technical:10+20*i,supplementary:20+20*i});
    for (const role of ['opus','astra']) {
      const technical=role==='opus';
      const verdict=technical?['CHANGES','NEEDS_EVIDENCE','APPROVE'][round-1]:
        fixed?'FINDINGS':'CLEAR';
      const id='F'+rows.length;
      const findings=['APPROVE','CLEAR'].includes(verdict)?[]:[id];
      rows.push({...pair,reviewer_model:technical?opus:author,review_id:pins.sources[round][role],
        verdict,findings});
      if (findings.length) {
        const test='pytest -k '+id;
        fixes.push({id,finding:'Synthetic regression',test,correction:'Restore the invariant',
          before:{command:test,result:'FAIL',head_sha:h,log_sha256:hash('red'+id)},
          after:{command:test,result:'PASS',head_sha:p.candidate,log_sha256:hash('green'+id)}});
      }
    }
  });
  if (fixed) {
    delete finish.technical;
    delete finish.supplementary;
    Object.assign(finish,{kind:'builder_correction',verdict:'BUILDER_FIXED',rounds,fixes,
      reviewed_parent:p.reviewed,check_run_id:123,checks:'pytest -q'});
  }
  rows.push(finish);
  const commit={sha:p.candidate,parents:[{sha:p.reviewed}]};
  const ci={id:123,path:'.github/workflows/ci.yml',event:'pull_request',head_sha:p.candidate,
    repository:{full_name:project},head_repository:{full_name:project},
    status:'completed',conclusion:'success',pull_requests:[{number,head:{sha:p.candidate}}]};
  f.github.rest.actions={getWorkflowRun:async ()=>({data:ci})};
  f.github.rest.repos.getCommit=async ()=>({data:commit});
  f.github.rest.repos.compareCommitsWithBasehead=async ({basehead})=>{
    const [left,right]=basehead.split('...');
    const chain=[...history,p.candidate];
    const ahead=chain.includes(left)&&chain.indexOf(right)>chain.indexOf(left);
    return {data:{status:ahead?'ahead':'diverged',merge_base_commit:{sha:ahead?left:p.base}}};
  };
  function comments() {
    return rows.map((row,i)=>({id:10*(i+1),created_at:timestamp,updated_at:timestamp,user:f.pr.user,
      body:'<!-- review-bound v1 -->\n```json\n'+JSON.stringify(row)+'\n```'}));
  }
  const check=async (expected='failure',edit=()=>{})=>{
    f.comments.splice(0,1,...comments());
    edit(f.comments);
    await run(f);
    assert.equal(f.statuses.length,1);
    assert.equal(f.statuses[0].context,'review-bound');
    assert.equal(f.statuses[0].state,expected,f.statuses[0].description);
  };
  return {...f,rows,finish,commit,ci,check};
}

test('only the pinned candidates can use paired evidence or a proven final correction',async ()=>{
  const policy=require('../.github/review-models.json');
  assert.equal(policy.historicalModels['gpt-6.2-astra'],'openai');
  assert.deepEqual(Object.keys(policy.groupedReviews.pulls),['21','22','23','24','26','27','28','29','30']);
  for (const key of Object.keys(policy.groupedReviews.pulls)) await historical(Number(key)).check('success');
});

test('empty archive, policy PR and fabricated or mismatched historical inputs fail closed',async ()=>{
  const registry=require('../.github/review-models.json');
  const f=historical();
  const original=registry.groupedReviews;
  try {
    registry.groupedReviews={};
    await f.check();
  } finally { registry.groupedReviews=original; }
  for (const change of [
    g=>{g.pr.number=g.context.payload.issue.number=g.finish.pull_number=34;},
    g=>{g.pr.user={id:19,login:'external'};},
    g=>{g.pr.head.repo.full_name='fork/project';},
    g=>{g.pr.head.sha=g.finish.head_sha=head;},
    g=>{g.pr.body+=' ';}, g=>{g.pr.body+='\nBuilt-by-effort: low';},
    g=>{g.rows[0].review_id=hash('different');},
    g=>{g.rows[0].reviewer_model='gpt-6.2-astra';},
    g=>{g.rows[1].verdict='APPROVE';},g=>{g.rows[0].verdict='CHANGES';},
    g=>{g.rows[1].verdict='UNVERIFIED';}, g=>{g.rows[0].findings=['unresolved'];},
    g=>{g.rows[1].effort='medium';},g=>{g.rows[0].author_effort='low';},
    g=>{g.rows[1].pr_body_sha256=hash('other');},g=>{g.rows[0].base_sha=head;},
    g=>{g.finish.technical=20;},g=>{g.finish.quota_evidence_sha256=hash('other');},
    g=>{g.finish.target_sha=head;},g=>{g.finish.repo='other/project';},
    g=>{delete g.finish.runtime_verified;},g=>{g.finish.evidence_sha256=hash('other');},
  ]) {const g=historical();change(g);await g.check();}
});

test('edited, missing, reordered, untrusted, revoked and malformed evidence blocks either route',async ()=>{
  for (const number of [21,22]) {
    for (const change of [
      c=>{c[0].user={id:9,login:'fake'};}, c=>{c.at(-1).user={...c[0].user,id:19};},
      c=>{c[0].updated_at='2026-12-13T00:00:00Z';},c=>c.splice(0,1),c=>c.pop(),
      c=>{c[0].body+='\nextra';}, c=>{c[0].id=c[1].id;},
      c=>c.push({...c[0],id:100,body:'<!-- review-bound v1 -->\nnull'}),
      c=>c.push({...c[0],id:100,body:c[0].body.replace('APPROVE','CHANGES')}),
      c=>c.splice(-2,0,{...c.at(-3),id:c.at(-3).id+1,
        body:c.at(-3).body.replace('APPROVE','CHANGES')}),
    ]) await historical(number).check('failure',change);
  }
});

test('every corrected finding, historical round, parent and CI association is mandatory',async ()=>{
  for (const change of [
    g=>g.finish.rounds.shift(),g=>g.finish.fixes.pop(),g=>{g.rows[0].verdict='APPROVE';},
    g=>{g.rows[1].findings=[];},g=>{g.rows[3].review_id=g.rows[1].review_id;},
    g=>{g.rows[5].verdict='UNVERIFIED';},g=>{g.rows[4].verdict='CHANGES';},
    g=>{g.finish.fixes[0].after.command='other';},g=>{g.finish.fixes[0].before.result='PASS';},
    g=>{delete g.finish.fixes[1].before.log_sha256;},g=>{g.finish.fixes[1].id=g.finish.fixes[0].id;},
    g=>{g.finish.fixes[1].before.head_sha=head;},g=>{g.finish.fixes[2].after.result='FAIL';},
    g=>{g.commit.parents.push({sha:base});},g=>{g.commit.parents[0].sha=head;},
    g=>{g.ci.head_sha=head;},g=>{g.ci.conclusion='failure';},g=>{g.ci.status='in_progress';},
    g=>{g.ci.path='.github/workflows/other.yml';},g=>{g.ci.repository.full_name='other/repo';},
    g=>{g.ci.head_repository.full_name='fork/repo';},g=>{g.ci.pull_requests[0].number=22;},
    g=>{g.ci.id=99;},g=>{g.ci.event='push';},g=>{g.finish.reviewed_parent=head;},
  ]) {const g=historical(21);change(g);await g.check();}
});

test('a pinned commit still needs an exact, stable target, transcript and author',async ()=>{
  for (const field of ['target','body','user','evidence','base','closed','head']) {
    const f=historical();
    let calls=0;
    f.github.rest.pulls.get=async ()=>{
      const now=structuredClone(f.pr);
      if (++calls===2) {
        if (field==='target') f.github.rest.repos.getBranch=async ()=>({data:{commit:{sha:head}}});
        if (field==='body') now.body+=' ';
        if (field==='user') now.user.id=99;
        if (field==='evidence') f.comments.pop();
        if (field==='base') now.base.ref='other';
        if (field==='closed') now.state='closed';
        if (field==='head') now.head.sha=head;
      }
      return {data:now};
    };
    if (['head','closed'].includes(field)) {
      await run(f);
      assert.equal(f.statuses.length,0);
    } else await f.check();
  }
  const stacked=historical(28);
  stacked.pr.base.ref='parent';
  stacked.github.rest.repos.getBranch=async ({branch})=>({data:{commit:{sha:branch==='main'?target:base}}});
  stacked.finish.target_sha=base;
  await stacked.check('success');
});

test('invalid declarations, unresolved evidence and ambiguous JSON never count',async ()=>{
  for (const change of [
    c=>{c[0].body=c[0].body.replace('"verdict":','"verdict":"CHANGES","verdict":');},
    c=>{c[1].body=c[1].body.replace('"effort":','"effort":"low","effort":');},
    c=>{c[0].body=c[0].body.replace('"APPROVE"','"CHANGES"');},
  ]) await historical().check('failure',change);
  const f=fixture();
  f.pr.body='Built-by: '+author;
  f.comments[0].body=f.comments[0].body.replace(hash(body),hash(f.pr.body));
  await run(f);
  assert.equal(f.statuses[0].state,'failure');
  const r=receipt();
  r.approvals[0].findings=['unresolved'];
  assert.throws(()=>evaluate(r,binding,models));
});

test('preflight distinguishes a human contributor from an owner or a declared model',()=>{
  const root='repos/fixture/project';
  const data=preflightData();
  const pr=data[root+'/pulls/7'];
  const check=()=>preflight(path=>data[path],binding.repository,7,'external',
    [opus+'@high',neon+'@high']);
  pr.user={id:43};
  assert.throws(check);
  pr.body='External patch';
  const b={...binding,pr_body_sha256:hash(pr.body)};
  data[root+'/commits/'+head+'/status'].statuses[0].description='v2 '+fingerprint(b)+' Awaiting owner receipt';
  assert.deepEqual(check(),b);
  pr.user={id:42};
  assert.throws(check);
});

function workflowSignal(f, event, branch, revision) {
  f.context.eventName = 'workflow_run';
  f.context.payload.workflow_run = {event, head_branch:branch, head_sha:revision,
    head_repository:{full_name:binding.repository}};
}

for (const branch of ['main','topic/parent']) {
  test('target advance invalidates an unchanged approved head on '+branch, async () => {
    const f=fixture({...receipt(),base_ref:branch});
    f.pr.base.ref=branch;
    await run(f);
    assert.equal(f.statuses.at(-1).state,'success');
    const moved='f'.repeat(40);
    if (branch==='main') f.context.sha=moved;
    f.github.rest.repos.getBranch=async args=>({data:{commit:{sha:args.branch===branch?moved:target}}});
    workflowSignal(f,'push',branch,moved);
    await run(f);
    assert.deepEqual(f.statuses.map(s=>s.state),['success','failure']);
    assert.equal(f.statuses.at(-1).sha,head);
    assert.match(f.statuses.at(-1).description,/Stale or mismatched receipt/);
  });
}

test('a target notification reaches every matching open PR, including after a failed lookup',async ()=>{
  const f=fixture();
  const second={...f.pr,number:8,head:{sha:'d'.repeat(40)}};
  const unrelated={...f.pr,number:9,base:{...f.pr.base,ref:'other'}};
  const list=f.github.paginate;
  f.github.paginate=async (fn,args)=>fn===f.github.rest.pulls.list ?
    [f.pr,second,unrelated] : list(fn,args);
  f.github.rest.pulls.get=async ({pull_number})=>{
    if (pull_number===7) throw Error('Transient PR read failure');
    assert.equal(pull_number,8);
    return {data:second};
  };
  workflowSignal(f,'push','main',target);
  await run(f);
  assert.ok(f.failures.length);
  assert.deepEqual(f.statuses.map(s=>s.sha),[second.head.sha]);
  assert.equal(f.statuses[0].state,'failure');
});

test('parent PR completion wakes a stacked target even on pre-notifier branches',async ()=>{
  const f=fixture();
  f.pr.base.ref='topic';
  workflowSignal(f,'pull_request','topic',base);
  await run(f);
  assert.deepEqual(f.statuses.map(s=>s.state),['failure']);
  f.statuses.length=0;
  f.context.payload.workflow_run.head_repository.full_name='fork/project';
  await run(f);
  assert.equal(f.statuses.length,0);
});

function removeObjection(f, action) {
  const objection={...f.comments[0], id:999,
    body:'<!-- review-bound v2 -->\n'+JSON.stringify({head_sha:f.pr.head.sha,verdict:'CHANGES'})};
  const payload=f.context.payload;
  payload.action=action;
  payload.comment={...objection};
  if (action==='edited') {
    payload.changes={body:{from:objection.body}};
    payload.comment.body='Withdrawn marker';
    f.comments.push(payload.comment);
  }
}

for (const action of ['deleted','edited']) {
  test('owner objection '+action+' stays blocking across later clean evaluations',async ()=>{
    for (const f of [fixture(),historical(22),historical(21)]) {
      if (f.check) await f.check('success');
      else await run(f);
      assert.equal(f.statuses[0].state,'success');
      removeObjection(f,action);
      await run(f);
      assert.equal(f.statuses.at(-1).state,'failure');
      // Neither the triggering payload nor the objection remains in this new run.
      delete f.context.payload.comment;
      delete f.context.payload.changes;
      delete f.context.payload.action;
      workflowSignal(f,'pull_request','topic',f.pr.head.sha);
      await run(f);
      assert.deepEqual(f.statuses.map(s=>s.state),['success','failure','failure']);
    }
  });
}

test('an observed owner objection cannot disappear between two workflow runs',async ()=>{
  const f=fixture();
  await run(f);
  f.comments.push({...f.comments[0],id:2,body:'<!-- review-bound v2 -->\n'+
    JSON.stringify({head_sha:head,verdict:'CHANGES'})});
  await run(f);
  f.comments.pop();
  await run(f);
  assert.deepEqual(f.statuses.map(s=>s.state),['success','failure','failure']);
});

test('status history can veto but cannot grant or substitute for missing evidence',async ()=>{
  const f=fixture();
  const list=f.github.paginate;
  f.github.paginate=async (fn,args)=>{
    if (fn===f.github.rest.repos.listCommitStatusesForRef) throw Error('Unavailable history');
    return list(fn,args);
  };
  await run(f);
  assert.equal(f.statuses[0].state,'failure');
  f.github.paginate=list;
  f.statuses.push({context:'review-bound',state:'success',description:'Approved'});
  f.comments.length=0;
  await run(f);
  assert.equal(f.statuses.at(-1).state,'failure');
});

test('normal discussion and non-owner edits cannot revoke genuine evidence',async ()=>{
  const f=fixture();
  removeObjection(f,'deleted');
  f.context.payload.comment.user={id:808,login:'someone-else'};
  await run(f);
  f.context.payload.comment={user:f.pr.user,id:801,body:'Thanks for clarifying.'};
  await run(f);
  assert.deepEqual(f.statuses.map(s=>s.state),['success','success']);
});

test('appending authentic records to an incomplete historical pair remains possible',async ()=>{
  const f=historical();
  await f.check('success');
  f.statuses.length=0;
  const all=f.comments.splice(0);
  for (const row of all) {
    f.comments.push(row);
    await run(f);
  }
  assert.deepEqual(f.statuses.map(s=>s.state),['failure','failure','success']);
});

test('fallback sweep invalidates a missed target change without refreshing valid statuses',async ()=>{
  const f=fixture({...receipt(),base_ref:'legacy'});
  f.pr.base.ref='legacy';
  await run(f);
  f.context.eventName='schedule';
  await run(f);
  assert.deepEqual(f.statuses.map(s=>s.state),['success']);
  f.github.rest.repos.getBranch=async ({branch})=>({data:{commit:{sha:branch==='legacy'?base:target}}});
  await run(f);
  await run(f);
  assert.deepEqual(f.statuses.map(s=>s.state),['success','failure']);
});

test('a delayed marked creation missing from the live conversation blocks later receipts',async ()=>{
  const f=fixture();
  removeObjection(f,'created');
  await run(f);
  f.context.payload.action='created';
  f.context.payload.comment={id:1000,user:f.pr.user,body:'Ordinary discussion'};
  await run(f);
  assert.deepEqual(f.statuses.map(s=>s.state),['failure','failure']);
});
