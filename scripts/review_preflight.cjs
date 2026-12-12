'use strict';

// Read-only. This command does not start a review or post a receipt.
const {execFileSync} = require('node:child_process');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {independent, fingerprint, declaration} = require('./review_bound.cjs');

const workflowPath = '.github/workflows/review-bound.yml';
const files = [workflowPath, '.github/workflows/review-metadata.yml', 'scripts/review_bound.cjs',
  'scripts/review_preflight.cjs', '.github/review-models.json'];

function preflight(get, repository, number, builder, reviewers) {
  const root = 'repos/' + repository;
  if (!Number.isSafeInteger(number) || number <= 0) throw Error('Supply one PR number');
  const project = get(root);
  if (!project.owner?.id || get('user').id !== project.owner.id || !project.permissions?.push ||
      !Array.isArray(get(root + '/issues/' + number + '/comments?per_page=1'))) {
    throw Error('The owner receipt path is unavailable');
  }
  const branch = name => get(root + '/branches/' + encodeURIComponent(name)).commit.sha;
  const live = branch(project.default_branch);
  const workflow = get(root + '/actions/workflows/review-bound.yml');
  if (workflow.state !== 'active' || workflow.path !== workflowPath) throw Error('Review consumer is inactive');
  for (const path of files) {
    const file = get(root + '/contents/' + path + '?ref=' + live);
    if (file.encoding !== 'base64' ||
        !Buffer.from(file.content, 'base64').equals(readFileSync(join(__dirname, '..', path)))) {
      throw Error('Use the installed default-branch consumer and model map');
    }
  }
  const readPR = () => get(root + '/pulls/' + number);
  const pr = readPR();
  if (pr.state !== 'open' || pr.merged || pr.locked || pr.number !== number ||
      pr.base.repo.full_name !== repository) throw Error('Expected an open unlocked PR');
  const author = declaration(pr,project.owner.id);
  const roles = [builder,...reviewers].map((value,i) => {
    if (i === 0 && value === 'external' && author.model === 'external') return value;
    const [model, effort, ...rest] = value.split('@');
    if (rest.length || !['high','xhigh'].includes(effort) ||
        (i === 0 && (model !== author.model || effort !== author.effort))) {
      throw Error('Invalid model plan or effort');
    }
    return model;
  });
  independent(require('../.github/review-models.json').models, roles[0], roles.slice(1));
  const head = pr.head.sha;
  const target = branch(pr.base.ref);
  const base = get(root + '/compare/' + target + '...' + head).merge_base_commit.sha;
  const binding = {repository, pr:number, head_sha:head, base_ref:pr.base.ref,
    target_sha:target, merge_base_sha:base, pr_body_sha256:author.hash};
  if (![head,target,base,live].every(id => typeof id === 'string' && /^[a-f0-9]{40}$/.test(id))) {
    throw Error('Missing live revision');
  }
  const status = get(root + '/commits/' + head + '/status').statuses
    .find(s => s.context === 'review-bound');
  const prefix = 'https://github.com/' + repository + '/actions/runs/';
  if (status?.state !== 'failure' || status.creator?.login !== 'github-actions[bot]' ||
      status.description !== 'v2 ' + fingerprint(binding) + ' Awaiting owner receipt' ||
      !status.target_url?.startsWith(prefix) || !/^\d+$/.test(status.target_url.slice(prefix.length))) {
    throw Error('Missing live review-bound v2 receipt path for this head and base');
  }
  const run = get(root + '/actions/runs/' + status.target_url.slice(prefix.length));
  if (run.id !== Number(status.target_url.slice(prefix.length)) || run.path !== workflowPath ||
      run.conclusion !== status.state || run.workflow_id !== workflow.id || run.head_sha !== live || run.status !== 'completed' ||
      !['workflow_run','issue_comment'].includes(run.event)) {
    throw Error('No completed run of the current trusted consumer');
  }
  const current = readPR();
  if (current.state !== 'open' || current.locked || current.merged || current.head.sha !== head ||
      current.body !== pr.body || current.user.id !== pr.user.id || current.base.ref !== pr.base.ref ||
      branch(pr.base.ref) !== target || branch(project.default_branch) !== live) {
    throw Error('PR or policy changed during preflight');
  }
  return binding;
}

if (require.main === module) {
  const [number, builder, ...reviewers] = process.argv.slice(2);
  const read = path => JSON.parse(execFileSync('gh', ['api', '--method', 'GET', path],
    {encoding:'utf8', stdio:['ignore','pipe','ignore']}));
  try {
    const binding = preflight(read, 'thepianistdirector/compute-commons', Number(number),
      builder, reviewers);
    console.log(JSON.stringify(binding));
  } catch (error) {
    console.error('Stop before audit.', error.status == null ? error.message : 'GitHub read failed.');
    process.exitCode = 1;
  }
}
module.exports = {preflight, files};
