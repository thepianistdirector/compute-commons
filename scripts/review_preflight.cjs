'use strict';

// Read-only. This command does not start a review or post a receipt.
const {execFileSync} = require('node:child_process');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {independent, fingerprint} = require('./review_bound.cjs');

const files = ['.github/workflows/review-bound.yml', 'scripts/review_bound.cjs',
  'scripts/review_preflight.cjs', '.github/review-models.json'];

function preflight(get, repository, number, builder, reviewers) {
  const root = 'repos/' + repository;
  if (!Number.isSafeInteger(number) || number <= 0) throw Error('Supply one PR number');
  const project = get(root);
  if (!project.owner?.id || get('user').id !== project.owner.id) {
    throw Error('The owner receipt path is unavailable');
  }
  const branch = name => get(root + '/branches/' + encodeURIComponent(name)).commit.sha;
  const live = branch(project.default_branch);
  const workflow = get(root + '/actions/workflows/review-bound.yml');
  if (workflow.state !== 'active') throw Error('Review consumer is inactive');
  for (const path of files) {
    const file = get(root + '/contents/' + path + '?ref=' + live);
    if (file.encoding !== 'base64' ||
        !Buffer.from(file.content, 'base64').equals(readFileSync(join(__dirname, '..', path)))) {
      throw Error('Use the installed default-branch consumer and model map');
    }
  }
  independent(require('../.github/review-models.json').models, builder, reviewers);
  const pr = get(root + '/pulls/' + number);
  if (pr.state !== 'open') throw Error('PR is closed');
  const head = pr.head.sha;
  const target = branch(pr.base.ref);
  const base = get(root + '/compare/' + target + '...' + head).merge_base_commit.sha;
  const binding = {repository, pr:number, head_sha:head, base_ref:pr.base.ref,
    target_sha:target, merge_base_sha:base};
  const status = get(root + '/commits/' + head + '/status').statuses
    .find(s => s.context === 'review-bound');
  const prefix = 'https://github.com/' + repository + '/actions/runs/';
  if (status?.creator?.login !== 'github-actions[bot]' ||
      status.description !== 'v2 ' + fingerprint(binding) + ' Awaiting owner receipt' ||
      !status.target_url?.startsWith(prefix) || !/^\d+$/.test(status.target_url.slice(prefix.length))) {
    throw Error('Missing live review-bound v2 receipt path for this head and base');
  }
  const run = get(root + '/actions/runs/' + status.target_url.slice(prefix.length));
  if (run.workflow_id !== workflow.id || run.head_sha !== live || run.status !== 'completed' ||
      !['workflow_run','issue_comment'].includes(run.event)) {
    throw Error('No completed run of the current trusted consumer');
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
