"use strict";
const el = id => document.getElementById(id);
const put = (id, value) => { el(id).textContent = value; };
const seconds = n => n == null ? "—" : n + " s";
let returned, source, generation = 0, previewId = 0, advice, selected, receipt, scope;

async function call(name, data) {
  const response = await fetch("/v1/" + name, {
    method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(data)
  });
  if (!response.ok) throw Error("Could not analyze this selection. Reset the example to try again.");
  return response.json();
}

function save(name, data) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type:"application/json"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function draw(report, run, interrupted) {
  const finish = run.finish_s;
  const slack = finish == null ? null : selected.deadline_s - finish;
  put("local", seconds(report.local.finish_s));
  put("best", seconds(report.fastest_single.finish_s));
  put("finish", seconds(finish));
  el("verdict").classList.toggle("late", slack == null || slack < 0);
  put("status", slack == null ? "No complete placement" :
      slack < 0 ? "Late by " + seconds(-slack) :
      slack === 0 ? "Exactly on time" : seconds(slack) + " to spare");
  put("note", "Single-host times use the original offers. Each bar shows one attempt from zero to " +
      seconds(Math.max(1, ...run.owner.map(a => a.end_s))) + " on the shared clock.");
  const span = Math.max(1, ...run.owner.map(a => a.end_s));
  const chart = el("timeline");
  chart.replaceChildren();
  for (const node of selected.nodes) {
    const row = document.createElement("div");
    row.textContent = node.name;
    const track = document.createElement("div");
    track.className = "track";
    for (const a of run.owner.filter(a => a.node === node.name)) {
      const bar = document.createElement("span");
      bar.className = "tile " + (a.outcome === "withdrawn" ? "lost" : a.attempt > 1 ? "retry" : "");
      bar.style.left = 100 * a.start_s / span + "%";
      bar.style.width = 100 * (a.end_s - a.start_s) / span + "%";
      bar.textContent = a.part;
      bar.title = "Tile " + a.part + " · " + a.start_s + "–" + a.end_s + " s · " + a.outcome;
      track.append(bar);
    }
    row.append(track);
    chart.append(row);
  }
  el("summary").replaceChildren();
  for (const item of [run.transfer_mib + " MiB transferred", run.estimated_j + " J estimated",
                     run.owner.length + " attempts"]) {
    const label = document.createElement("span");
    label.textContent = item;
    el("summary").append(label);
  }
  document.querySelector("#legend span").textContent = interrupted ? "Accepted" : "Planned";
  put("settlement", !interrupted ? "Planned slots only. Simulate withdrawal for a receipt." : (run.completions ? "One result · " + run.result.toLocaleString("en-US") :
      "No final result") + (interrupted ? (run.settled ? " · Ledgers agree at " + seconds(run.settled_s) :
        " · Disputed receipt") : " · Planned slots only"));
  el("rows").replaceChildren();
  for (const a of run.owner) {
    const row = el("rows").insertRow();
    for (const value of [a.part, a.node, a.start_s + "–" + a.end_s, a.outcome]) {
      row.insertCell().textContent = value;
    }
  }
}

async function refresh() {
  const id = ++generation;
  selected = receipt = advice = returned = scope = undefined;
  for (const key of ["local", "best", "finish"]) put(key, "–");
  for (const key of ["timeline", "summary", "settlement", "note", "rows", "advice"]) put(key, "");
  for (const node of source.nodes) put("reason-" + node.name, "");
  el("verdict").classList.remove("late");
  put("status", "Comparing slots…");
  for (const button of ["download","use","export"]) el(button).disabled = true;
  put("error", "");
  put("review", "");
  el("apply").disabled = el("returned").disabled = true;
  if (!el("deadline").checkValidity()) {
    put("status", "No current plan");
    put("error", "Choose a whole deadline between 1 and 120 seconds.");
    return;
  }
  const request = structuredClone(source);
  request.deadline_s = el("deadline").valueAsNumber;
  if (el("regional").checked) request.regions = ["south"];
  const include = request.nodes.filter(n => el("device-" + n.name).checked).map(n => n.name);
  const subset = {...request,nodes:request.nodes.filter(n => include.includes(n.name))};
  const interrupted = el("revoke").checked && include.includes("campus");
  const trial = {request:subset, loan:"overnight", node:"campus",
                 disconnect_s:4,revoke_s:7,reconnect_s:22};
  try {
    const [report, suggestion, run, graph] = await Promise.all([
      call("job.simulate", subset),
      call("assistant.suggest", {request,include,goal:el("goal").value,history:[]}),
      interrupted ? call("loan.replay",trial) : null,
      call("capacity.inspect",request)
    ]);
    if (id !== generation) return;
    selected = subset;
    scope = {request, include};
    receipt = run ? {trial,school:run.school,owner:run.owner} : report;
    advice = suggestion;
    for (const [name, node] of Object.entries(graph.nodes)) {
      put("reason-" + name, node.refusals.length ? "Excluded · " + node.refusals.join(", ") :
        node.memory_gib + " GiB · " + node.region + " · ready at " + seconds(node.ready_s));
    }
    put("advice", suggestion.proposal ?
      suggestion.proposal.use.join(" + ") + " · " + seconds(suggestion.finish_s) +
      " · " + suggestion.estimated_j + " J estimated. " + suggestion.reason.replace("finish_s","finish time").replace("estimated_j","energy").replace("transfer_mib","transfer volume") :
      suggestion.reason);
    el("use").disabled = !suggestion.proposal;
    el("download").disabled = el("export").disabled = el("returned").disabled = false;
    put("download",run ? "Save receipt ↓" : "Save plan ↓");
    draw(report, run || {...report.pool,owner:report.pool.parts.map(a => ({
      ...a,attempt:1,outcome:"planned"}))},interrupted);
  } catch (error) {
    if (id === generation) {
      put("status", "No current plan");
      put("error", error.message);
    }
  }
}

function reset() {
  el("deadline").value = source.deadline_s;
  el("goal").value = "finish";
  el("regional").checked = false;
  el("revoke").checked = true;
  for (const n of source.nodes) el("device-" + n.name).checked = true;
  refresh();
}

async function start() {
  source = await (await fetch("/scenario.json")).json();
  for (const node of source.nodes) {
    const label = document.createElement("label");
    const field = document.createElement("input");
    field.type = "checkbox";
    field.id = "device-" + node.name;
    field.disabled = node.name === source.local;
    const reason = document.createElement("span");
    reason.id = "reason-" + node.name;
    label.append(field, node.name + " · " + (["cpu","gpu"].includes(node.kind) ? node.kind.toUpperCase() : node.kind), reason);
    el("profiles").append(label);
  }
  el("deadline").addEventListener("input", refresh);
  document.addEventListener("change", event => {
    if (event.target !== el("returned") && event.target !== el("deadline")) refresh();
  });
  el("returned").onchange = async event => {
    const file = event.target.files[0];
    event.target.value = "";
    if (!file || !scope || el("returned").disabled) return;
    const id = ++previewId;
    const current = scope;
    put("review", "Checking proposal…");
    el("apply").disabled = true;
    try {
      if (file.size > 65536) throw Error();
      const proposal = JSON.parse(await file.text());
      const preview = await call("advice.preview", {...current, proposal});
      if (id !== previewId || current !== scope) return;
      if (!preview.acceptable) {
        const blocked = Object.keys(preview.refusals);
        put("review", blocked.length ? "Ineligible slots: " + blocked.join(", ") :
            "The proposed subset misses the deadline.");
        return;
      }
      returned = preview.keep;
      put("review", "Keep " + returned.join(", ") + ". Remove " +
          (preview.remove.join(", ") || "none") + ". Before withdrawal: " + seconds(preview.finish_s));
      el("apply").disabled = false;
    } catch {
      if (id === previewId && current === scope) put("review", "Invalid or stale proposal. Export the current selection again.");
    }
  };
  el("apply").onclick = () => {
    for (const n of source.nodes) el("device-" + n.name).checked = returned.includes(n.name);
    refresh();
  };
  el("reset").onclick = reset;
  el("use").onclick = () => {
    for (const n of source.nodes)
      el("device-" + n.name).checked = advice.proposal.use.includes(n.name);
    refresh();
  };
  el("download").onclick = () => save("school-run.json",receipt);
  let exportId = 0;
  el("export").onclick = async () => {
    const plan = generation;
    const id = ++exportId;
    const current = () => plan === generation && id === exportId;
    try {
      const brief = await call("brief.export", scope);
      if (!current()) return;
      save("school-brief.json", brief);
      put("error", "");
    } catch (error) {
      if (current()) put("error", error.message);
    }
  };
  reset();
}
start().catch(() => put("error","The school fixture is unavailable."));
