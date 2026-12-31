"use strict";
const $ = id => document.getElementById(id);
const value = id => $(id).value.trim();
function node(tag, text, cls) {
  const el = document.createElement(tag);
  el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
const token = location.hash.slice(1);
async function api(path, data) {
  const response = await fetch("/api/" + path, {
    headers: {"X-TestHub": token, "Content-Type": "application/json"},
    method: data ? "POST" : "GET", body: JSON.stringify(data)
  });
  if (response.status === 403) throw Error("链接无效，请从终端重新打开完整的 TestHub 链接。");
  if (response.headers.get("Content-Type") === "image/png") return response.blob();
  const result = await response.json();
  if (!response.ok) throw Error(result.error || "无法读取数据，请刷新重试。");
  return result;
}
function error(e) {
  $("error").hidden = false;
  $("error").textContent = e instanceof TypeError ? "工作台已断开，请检查终端服务并重新打开链接。" : e.message;
  $("error").scrollIntoView();
}
let timer;
async function copy(text) {
  if (!text) return;
  try {
    await navigator.clipboard.writeText(text);
    $("toast").hidden = false;
    $("toast").textContent = "命令已复制，请在项目根目录执行";
    clearTimeout(timer);
    timer = setTimeout(() => $("toast").hidden = true, 2400);
  } catch {
    window.prompt("请手动复制命令", text);
  }
}
const labels = {web:"Web", android:"Android", ios:"iOS"};
const names = {deepseek:"DeepSeek", "deepseek-shared":"DeepSeek · LLM_API_KEY", openai:"OpenAI", gemini:"Google Gemini", kimi:"Kimi 国际站",
  "kimi-cn":"Kimi 中国站", agnes:"Agnes AI", claude:"Claude Code", codex:"Codex CLI"};
let context, runs = [], kind = "smoke", custom = false, version = 0;
const chosen = {android:new Set(["anna"]), ios:new Set(["clara"]), web:new Set(["amelie"])};

function configure() {
  const mobile = kind === "android" || kind === "ios";
  $("site").hidden = mobile || !custom;
  $("sourceFields").hidden = !mobile || !custom;
  $("example").hidden = custom;
  $("exampleTitle").textContent = mobile ? "TinyTodo · 内置演示应用" : "练习订单";
  $("exampleText").textContent = mobile ? "自动构建项目自带的应用，测试员会探索主要功能并记录疑似问题。" :
    "测试员在 Chromium 中完成三次点击，再读取回执码，由程序核对结果。";
  $("target").hidden = kind === "web";
  $("fixture").textContent = mobile ? "演示应用" : "内置自测";
  $("custom").textContent = mobile ? "我的应用" : "指定网站";
  $("fixture").setAttribute("aria-pressed", !custom);
  $("custom").setAttribute("aria-pressed", custom);
  $("people").hidden = kind === "smoke";
  preview();
}
function mode(next) {
  kind = next;
  custom = kind === "web";
  document.querySelectorAll("[data-kind]").forEach(b => b.setAttribute("aria-pressed", b.dataset.kind === kind));
  const prev = $("provider").options.length ? value("provider") : "deepseek";
  $("provider").replaceChildren();
  for (const [key, label] of Object.entries(names)) {
    if (kind !== "smoke" || context.models[key]) $("provider").add(new Option(label, key));
  }
  if (!prev || (kind === "smoke" && !context.models[prev])) {
    $("provider").add(new Option("请选择模型服务", "", true, true), 0);
    $("model").value = "";
  } else $("provider").value = prev;
  $("options").replaceChildren();
  $("people").open = false;
  for (const p of context.personas.filter(p => p.platform === kind)) {
    const label = document.createElement("label");
    const box = document.createElement("input");
    box.type = "checkbox";
    box.checked = chosen[kind].has(p.id);
    box.addEventListener("input", () => box.checked ? chosen[kind].add(p.id) : chosen[kind].delete(p.id));
    label.append(box, p.id, node("span", (p.device.name || p.device.simulator) + " · " + p.locale));
    $("options").append(label);
  }
  configure();
}
let pending, draft;
function preview() {
  const v = ++version;
  clearTimeout(pending);
  draft = null;
  $("start").disabled = $("copy").disabled = true;
  $("validation").hidden = true;
  $("secret").textContent = "";
  const provider = value("provider");
  $("model").placeholder = context.models[provider] || (provider === "claude" ? "sonnet" : "CLI 默认模型");
  const ids = [...(chosen[kind] || [])];
  $("chosen").textContent = ids.length ? ids.join("、") + " · 点击更改" : "未选择";
  const data = {kind, custom, ids, provider, repo:value("repo"), model:value("model")};
  if (!$("site").hidden) data.url = value("url");
  if (custom && !$("sourceFields").hidden) {
    for (const key of ["source", "directory", "app"]) data[key] = value(key);
  }
  const target = data.url ?? data.source ?? (kind === "smoke" ? "内置自测" : "TinyTodo");
  const summary = [
    ["测试目标",target || "待填写"], ["测试员",kind === "smoke" ? "amelie · Chromium" : ids.join("、")],
    ["模型",data.model || context.models[provider] || names[provider]],
    ["工作流仓库",data.repo], ["报告","自动下载 · 本机解密"]
  ];
  $("review").replaceChildren(...summary.flatMap(([key,text]) => [node("dt",key),node("dd",text || "待选择")]));
  $("cost").textContent = kind === "smoke" ? "提交将使用 Actions，最多请求模型 5 次，可能产生费用。" :
    "提交将使用 " + ids.length + " 台设备的 Actions 和模型额度。";
  collect();
  pending = setTimeout(async () => {
    try {
      const result = await api("plan", data);
      if (v !== version) return;
      $("command").textContent = result.command;
      draft = data;
      $("start").disabled = sending;
      $("copy").disabled = false;
      $("secret").textContent = "仓库需配置 " + result.secret + (["android","ios"].includes(kind) ? " 和 ARTIFACT_PASSPHRASE" : "") + "。";
    } catch (e) {
      if (v !== version) return;
      $("validation").hidden = false;
      $("validation").textContent = e instanceof TypeError ? "工作台已断开，请重新启动。" : e.message;
      $("command").textContent = "请先检查配置。";
    }
  }, 100);
}

let sending = false, latestTasks = [], generation = 0;
const taskTypes = {smoke:"Web 快测", ...labels, web:"网站探索", import:"已接入任务"};
const phases = {checking:"检查环境", submitting:"正在提交", queued:"等待执行", running:"正在运行",
  collecting:"下载与解密中", ready:"报告已就绪", error:"需要处理"};
const outcomes = {success:"成功", failure:"失败", cancelled:"已取消", timed_out:"超时", skipped:"已跳过",
  neutral:"中立", action_required:"等待操作", startup_failure:"启动失败", stale:"已失效"};
function collect() {
  const repo = value("repo"), input = value("run");
  const match = input.match(/^(?:https:\/\/github\.com\/([^/]+\/[^/]+)\/actions\/runs\/)?([1-9][0-9]{0,19})\/?$/i);
  let message = "";
  if (input) {
    if (!match) message = "请填写数字编号或完整的 GitHub Actions 运行链接。";
    else if (!repo) message = "请先填写工作流仓库。";
    else if (match[1] && match[1].toLowerCase() !== repo.toLowerCase()) message = "链接与工作流仓库不一致，请核对。";
    else if (runs.some(r => r.id === match[2])) message = "本地已有同编号记录，请在「测试记录」中查看。";
  }
  $("get").disabled = !input || !!message || sending;
  $("collectHint").textContent = message || "仅接入当前仓库的任务，不会重复发起测试。";
}

async function submit(path, data) {
  if (sending || !data) return;
  sending = true;
  $("start").disabled = $("get").disabled = true;
  $("error").hidden = true;
  // Each click has one identity. A lost response is reconciled via the task list.
  try {
    await api(path, {...data, request:crypto.randomUUID().replaceAll("-", "")});
    if (path === "track") $("run").value = "";
    showPage("tasks");
  } catch (e) {
    if (e instanceof TypeError) error(new Error("连接中断，请先查看任务进度或 GitHub Actions，避免重复提交。"));
    else error(e);
  } finally {
    sending = false;
    $("start").disabled = !draft;
    collect();
  }
}

function taskCard(task) {
  const card = node("article","","card task");
  const head = node("div","","line");
  const title = node("h2",taskTypes[task.kind] + (task.run ? " · #" + task.run : ""));
  const phase = task.phase;
  const badRun = task.conclusion && task.conclusion !== "success";
  const warning = phase === "error" || badRun;
  head.append(title,node("span",phases[phase],"badge" + (warning ? " warn" : "")));
  card.append(head,node("p",task.repo + " · " + new Date(task.started * 1000).toLocaleString("zh-CN")));
  const progress = node("div","","progress");
  const index = phase === "ready" ? 4 : task.conclusion || phase === "collecting" ? 3 :
    phase === "running" || (phase === "error" && task.jobs.length) ? 2 :
    phase === "queued" || (phase === "error" && task.run) ? 1 : 0;
  ["提交 / 接入","排队","运行测试","取回报告"].forEach((label, i) => {
    const state = i === 2 && badRun ? "failed" : i < index ? "done" : i === index ? (phase === "error" ? "failed" : "now") : "";
    progress.append(node("span",label,state));
  });
  card.append(progress);
  const jobs = task.jobs.filter(job => job.conclusion !== "skipped");
  if (jobs.length) {
    const list = document.createElement("details");
    list.open = !task.finished || !!badRun;
    const done = jobs.filter(job => job.status === "completed").length;
    list.append(node("summary","作业进度 · " + done + " / " + jobs.length + " 已结束"));
    for (const job of jobs) {
      const line = node("div","","job");
      const label = node("div",job.name);
      if (job.step) label.append(node("small",job.step));
      const state = outcomes[job.conclusion] || (job.status === "in_progress" ? "运行中" : "等待中");
      line.append(label,node("span",state,"badge " + (job.conclusion && job.conclusion !== "success" ? "warn" : "")));
      list.append(line);
    }
    card.append(list);
  }
  if (badRun) card.append(node("p","工作流" + (outcomes[task.conclusion] || task.conclusion) + "，已生成的报告可能不完整。","notice"));
  if (task.message) card.append(node("p",task.message,"notice"));
  const actions = node("div","","line actions");
  const link = node("a","在 GitHub 查看 ↗");
  link.href = "https://github.com/" + task.repo + "/actions" + (task.run ? "/runs/" + task.run : "");
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  actions.append(link);
  if (phase === "ready" || (phase === "error" && runs.some(r => r.id === task.run))) {
    const button = node("button","查看报告");
    button.onclick = () => detail(task.run);
    actions.append(button);
  } else if (phase === "error" && task.run) {
    const retry = node("button",task.conclusion ? "重试取回" : "重新跟踪");
    retry.onclick = () => submit("track",{repo:task.repo,run:task.run});
    actions.append(retry);
  } else if (phase === "error") {
    const back = node("button","返回配置");
    back.onclick = () => showPage("create");
    actions.append(back);
  }
  card.append(actions);
  return card;
}
function showTasks(tasks) {
  const active = tasks.filter(t => !t.finished).length;
  $("activeCount").hidden = active === 0;
  $("activeCount").textContent = active;
  const list = $("taskList");
  if (!tasks.length) {
    const empty = node("div","","card empty");
    const create = node("button","新建测试");
    create.onclick = () => showPage("create");
    empty.append(node("b","暂无跟踪任务"),node("p","在工作台发起测试，或输入已有运行编号接入。"),create);
    list.replaceChildren(empty);
    return;
  }
  const cards = new Map([...list.children].map(el => [el.dataset.id,el]));
  const nodes = tasks.map(task => {
    const old = cards.get(task.id);
    const key = JSON.stringify(task);
    if (old && old.dataset.key === key) return old;
    const card = taskCard(task);
    card.dataset.id = task.id;
    card.dataset.key = key;
    return card;
  });
  if (nodes.some((el,index) => list.children[index] !== el) || nodes.length !== list.children.length)
    list.replaceChildren(...nodes);
}
let polling;
async function poll() {
  const current = ++generation;
  clearTimeout(polling);
  try {
    const tasks = await api("tasks");
    if (current !== generation) return;
    const ready = tasks.some(t => t.phase === "ready" && !latestTasks.some(old => old.id === t.id && old.finished));
    latestTasks = tasks;
    showTasks(tasks);
    updateCleanButton();
    if (ready) await refresh();
    if ($("error").dataset.poll) {
      $("error").hidden = true;
      delete $("error").dataset.poll;
    }
  } catch (e) {
    if (!$("error").dataset.poll) {
      error(e);
      $("error").dataset.poll = "1";
    }
  } finally {
    if (current === generation) polling = setTimeout(poll, latestTasks.some(t => !t.finished) ? 2000 : 8000);
  }
}
const states = {setup_error:"环境异常", error:"执行异常", unverified_report:"未验证", "model api":"模型异常",
  "no screen":"无有效截图", stuck:"操作受阻", looped:"重复操作", "no report":"缺少报告",
  "out of budget":"预算耗尽", "out of turns":"轮次耗尽"};
function problem(row) {
  if (row.status && !["finished","verified","ok","receipt_verified","site_checked"].includes(row.status))
    return Object.hasOwn(states, row.status) ? states[row.status] : row.status;
  return row.count === null ? "缺少有效清单" : "";
}
function renderList(el, list) {
  el.replaceChildren();
  if (!list.length) {
    el.append(node("p", runs.length ? "没有匹配的记录，请更换搜索条件。" : "暂无本地报告。可以先查看示例，或在解密报告后刷新记录。"));
    return;
  }
  for (const run of list) {
    const rows = run.rows;
    const platforms = [...new Set(rows.map(r => labels[r.platform]).filter(Boolean))].join(" / ");
    const incomplete = rows.some(problem);
    const count = rows.reduce((total, row) => total + row.count, 0);
    const tag = !rows.length ? "仅摘要" : incomplete ? (rows.length === 1 ? problem(rows[0]) : "部分结果异常") : count + " 条疑似问题";
    const button = node("button", "", "row");
    button.append(node("span", run.id), node("small", [platforms, rows.map(r => r.name).filter(Boolean).join(" / ")].filter(Boolean).join(" · ")),
      node("span", tag, "badge " + (incomplete || count ? "warn" : !rows.length ? "gray" : "")),
      node("small", new Date(run.time * 1000).toLocaleString("zh-CN", {month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit"}), "time"),
      node("span", "›"));
    button.onclick = () => detail(run.id);
    el.append(el.id === "all" ? selectableRun(run.id, button) : button);
  }
}
function filter() {
  const needle = value("search").toLowerCase(), platform = value("platform");
  renderList($("all"), runs.filter(run =>
    (!platform || run.rows.some(r => r.platform === platform)) &&
    [run.id, ...run.rows.map(r => r.name)].some(s => s.toLowerCase().includes(needle))));
}
async function refresh() {
  runs = await api("runs");
  syncSelection();
  renderList($("recent"), runs.slice(0,3));
  filter();
  collect();
}
function fold(title, text) {
  const el = document.createElement("details");
  el.append(node("summary", title), node("pre", text));
  return el;
}
const levels = {major:"严重",blocker:"阻塞",minor:"一般",cosmetic:"外观"};
function shot(path, id, thumbnail = false) {
  const button = node("button", "截图 " + id);
  if (thumbnail) {
    button.className = "thumbnail";
    const img = document.createElement("img");
    img.alt = "";
    button.prepend(img);
    const unavailable = () => {
      button.textContent = "截图 " + id + " 不可用";
      button.disabled = true;
    };
    img.onerror = unavailable;
    api(path + "/" + id).then(blob => {
      if (!button.isConnected) return;
      const url = URL.createObjectURL(blob);
      img.onload = () => URL.revokeObjectURL(url);
      img.onerror = () => { URL.revokeObjectURL(url); unavailable(); };
      img.src = url;
    }).catch(unavailable);
  }
  button.onclick = async () => {
    button.disabled = true;
    try {
      const blob = await api(path + "/" + id);
      if (!button.isConnected || !button.closest("dialog[open], #compare:not([hidden])")) return;
      $("shotTitle").textContent = "截图 " + id;
      $("picture").querySelector("img").src = URL.createObjectURL(blob);
      $("picture").showModal();
    } catch {
      button.textContent = "截图不可用";
    } finally { button.disabled = false; }
  };
  return button;
}
function smokeEvidence(article, row, path) {
  const {fixture, verified, receipt, steps, inferred} = row.smoke;
  if (fixture) {
    const banner = node("div", "", "receipt" + (verified ? "" : " warn"));
    banner.append(node("b", verified ? "回执校验通过" : "回执校验未确认"),
      node("span", verified ? receipt : "请核对执行记录"));
    article.append(banner);
  }
  if (!steps.length) {
    article.append(node("p","缺少可核对的操作记录，请查看留存截图。"));
    return;
  }
  const section = node("section","","walkthrough" + (fixture ? " practice" : ""));
  section.append(node("b","操作步骤"), node("small", inferred ?
    "根据练习订单的页面变化还原点击顺序。点击截图可放大。" :
    "按浏览器执行顺序排列。点击截图可放大。"));
  const grid = node("ol");
  function frame(id, title, note) {
    const item = node("li");
    item.append(node("strong", title), node("small", note), shot(path,id,true));
    grid.append(item);
  }
  for (const step of steps) {
    const point = step.point ? " (" + step.point.join(", ") + ")" : "";
    frame(step.before, step.title, (step.button ? "点击 " + step.button : "") + point);
  }
  const last = verified ? "04" : steps[steps.length-1].after;
  if (row.shots.includes(last) || verified)
    frame(last, verified ? "显示回执" : "操作后页面", verified ? "回执码 " + receipt : "最后一张截图");
  section.append(grid);
  article.append(section);
}
let detailVersion = 0;
async function detail(id) {
  const request = ++detailVersion;
  const path = id ? "runs/" + id : "demo";
  const body = $("body");
  $("runTitle").textContent = id || "LocalSend · 示例报告";
  body.replaceChildren(node("p","正在读取报告…"));
  $("detail").showModal();
  try {
    const run = await api(path);
    if (request !== detailVersion) return;
    body.replaceChildren();
    if (run.summary) body.append(fold("查看汇总摘要", run.summary));
    run.rows.forEach((row,index) => {
      const article = document.createElement("article");
      const title = [labels[row.platform], row.name, row.score == null ? "" : row.score + " / 10"].filter(Boolean).join(" · ");
      article.append(node("b", title || "运行状态"));
      if (row.status === "site_checked") article.append(node("p", "指定网站 · 已完成快测"));
      if (problem(row)) article.append(node("p", problem(row) + "。请核对本机运行日志和报告。", "warn"));
      if (row.count !== null) article.append(node("p", row.count + " 条疑似问题"));
      if (row.smoke) smokeEvidence(article,row,path + "/" + index);
      if (row.quality) article.append(qualityPanel(row));
      for (const issue of row.issues || []) {
        const item = node("div", "", "issue");
        const level = Object.hasOwn(levels,issue.severity) ? levels[issue.severity] : "未分级";
        item.append(node("span",level,"badge warn"), node("strong",issue.title || "未命名问题"), node("p",issue.screen));
        for (const ref of issue.screens) item.append(shot(path + "/" + index, ref));
        article.append(item);
      }
      if (row.report) article.append(fold(row.smoke?.fixture ? "查看执行摘要" : "查看测试员原文",row.report));
      if (row.shots?.length && (!row.smoke?.steps.length || row.shots.some(id => Number(id) > row.smoke.steps.length + 1))) {
        const gallery = document.createElement("details");
        gallery.append(node("summary","全部截图 · " + row.shots.length));
        for (const ref of row.shots) gallery.append(shot(path + "/" + index,ref));
        article.append(gallery);
      }
      body.append(article);
    });
    if (run.rows.some(row => row.trace)) body.append(fold("在终端打开路径地图", "python3 scripts/dashboard.py " + (id ? "runs/" + id : "--demo")));
    if (!body.children.length) body.append(node("p","未找到可读取的报告。"));
  } catch(e) { if (request === detailVersion) body.replaceChildren(node("p",e.message)); }
}

const diskLabels = {project:"源码和其他项目文件", git:"Git 仓库", runs:"测试记录与实验文件", cache:"可清理缓存和依赖", emulator:"旧模拟器磁盘"};
let disk, scanning = false;
function bytes(n) {
  const i = n ? Math.min(4, Math.floor(Math.log10(n) / 3)) : 0;
  return Number((n / 1000 ** i).toFixed(2)) + " " + ["B","KB","MB","GB","TB"][i];
}
function diskMessage(message, warning = false) {
  $("diskStatus").hidden = !message;
  $("diskStatus").classList.toggle("warn", warning);
  $("diskStatus").textContent = message;
}
function updateCleanButton() {
  const busy = latestTasks.some(t => !t.finished);
  const size = disk && disk.sizes.cache + ($("includeAvd").checked ? disk.sizes.emulator : 0);
  $("clean").disabled = scanning || !size || !!disk.warning || busy;
  $("clean").textContent = busy ? "任务结束后可清理" : "一键清理";
}
function diskSelection() {
  if (!disk) return;
  const items = disk.groups.filter(g => !g.optional || $("includeAvd").checked);
  const size = items.reduce((sum, g) => sum + g.size, 0);
  $("diskFree").textContent = bytes(size);
  $("diskCount").textContent = items.length + " 个位置 · " + items.reduce((sum,g) => sum + g.count, 0) + " 个文件";
  updateCleanButton();
  const list = $("diskList");
  list.replaceChildren();
  if (!items.length) list.append(node("p","暂无待清理的缓存。"));
  const groups = new Map();
  for (const item of items) {
    if (!groups.has(item.label)) groups.set(item.label, []);
    groups.get(item.label).push(item);
  }
  for (const [label, paths] of groups) {
    const block = node("details","");
    const title = node("summary",label);
    title.append(node("span",paths.length + " 个位置","badge gray"), node("b",bytes(paths.reduce((sum,p) => sum + p.size,0))));
    block.append(title);
    for (const entry of paths) {
      const line = node("div","","line");
      line.append(node("code",entry.path), node("small",bytes(entry.size)));
      block.append(line);
    }
    list.append(block);
  }
}
function renderStorage() {
  $("scanTime").textContent = "当前项目目录 · " + new Date().toLocaleTimeString("zh-CN") + " 扫描";
  $("diskTotal").textContent = bytes(disk.total);
  $("diskAlert").hidden = disk.sizes.cache < 1e9;
  $("diskOption").hidden = !disk.sizes.emulator;
  $("includeAvd").checked = false;
  $("diskLegend").replaceChildren();
  $("diskBar").replaceChildren();
  let offset = 0;
  for (const [key, label] of Object.entries(diskLabels)) {
    const size = disk.sizes[key];
    const term = node("dt",label);
    term.prepend(node("i","","disk-" + key));
    $("diskLegend").append(term,node("dd",bytes(size)));
    const segment = document.createElementNS("http://www.w3.org/2000/svg","rect");
    const width = disk.total ? size / disk.total * 100 : 0;
    segment.setAttribute("class","disk-" + key);
    segment.setAttribute("x",offset);
    segment.setAttribute("width",width);
    segment.setAttribute("height",10);
    $("diskBar").append(segment);
    offset += width;
  }
  diskSelection();
}
async function scanStorage(clean = false) {
  if (scanning) return;
  scanning = true;
  $("rescan").disabled = $("includeAvd").disabled = $("clean").disabled = true;
  diskMessage(clean ? "正在核对清单并清理，请稍候…" : "正在统计磁盘占用…");
  try {
    disk = clean ? await api("storage/clean", {snapshot:disk.snapshot, emulator:$("includeAvd").checked}) : await api("storage");
    const result = clean ? "已清理 " + bytes(disk.removed) + "。" + (disk.failed ? disk.failed + " 个文件已变更或无法删除。" : "") : "";
    diskMessage(result + disk.warning, !!(disk.failed || disk.warning));
    renderStorage();
  } catch (e) {
    diskMessage((e instanceof TypeError ? "工作台连接中断。" : e.message) + " 请重新扫描。",true);
    $("scanTime").textContent = "尚未获取最新统计";
    disk = null;
  } finally {
    scanning = false;
    updateCleanButton();
    $("rescan").disabled = false;
    $("includeAvd").disabled = !disk;
  }
}
$("includeAvd").onchange = diskSelection;
$("rescan").onclick = () => scanStorage();
$("clean").onclick = () => {
  if (!disk || scanning) return;
  const extra = $("includeAvd").checked ? "\n将永久删除旧模拟器中的应用和数据。" : "";
  if (window.confirm("清理清单中的 " + $("diskFree").textContent + " 文件？请先停止相关构建和模拟器。" + extra +
    "\n保留测试报告、截图、源码和实验脚本。")) scanStorage(true);
};

const tips = {
  gh:["GitHub CLI","用于提交工作流和下载报告。安装后执行 gh auth login。"],
  bash:["Bash","用于运行 setup.sh 和 collect.sh。Windows 可使用 Git Bash。"],
  openssl:["OpenSSL","用于解密报告。请确认支持 pkeyutl 和 enc -pbkdf2。"],
  tar:["tar","用于解包已解密的报告。"],
  "results_public.pem":["结果公钥","首次使用请运行安装脚本，替换模板公钥。"],
  private:["本机解密私钥","检查 ~/.mobile-agent-testers/OWNER_REPO.pem。已有报告请保留原私钥。"],
  "lark-cli":["lark-cli","仅飞书机器人需要。"],
  "feishu.json":["配对配置","位于 ~/.mobile-agent-testers/feishu.json。"]
};
async function check() {
  context = await api("context");
  $("origin").textContent = (context.repo || "未识别 GitHub origin") + " · 只检查本机命令和文件是否存在，未验证登录、密钥配对和远端权限。";
  $("required").replaceChildren();
  $("optional").replaceChildren();
  for (const [name, present] of Object.entries(context.tools)) {
    const [title, hint] = tips[name];
    const block = node("div","","tool");
    const line = node("div","","line");
    line.append(node("b",title),node("span",present ? "已找到" : "未找到","badge " + (present ? "" : "gray")));
    block.append(line,node("small",hint));
    $(["lark-cli","feishu.json"].includes(name) ? "optional" : "required").append(block);
  }
}
function showPage(page) {
  document.querySelectorAll("main>section").forEach(el => el.hidden = el.id !== page);
  document.querySelectorAll("nav button").forEach(b => {
    if (b.dataset.page === page) b.setAttribute("aria-current","page");
    else b.removeAttribute("aria-current");
  });
  if (page === "history") refresh().catch(error);
  if (page === "compare") openComparison();
  if (page === "tasks") poll();
  if (page === "storage") scanStorage();
  window.scrollTo(0,0);
}
setupAnalysis();
document.querySelectorAll("[data-page]").forEach(button => button.onclick = () => showPage(button.dataset.page));
document.querySelectorAll("[data-close]").forEach(b => b.onclick = () => b.closest("dialog").close());
$("picture").onclose = () => URL.revokeObjectURL($("picture").querySelector("img").src);
$("demo").onclick = () => detail();
$("refresh").onclick = () => refresh().catch(error);
$("recheck").onclick = () => check().catch(error);
$("search").oninput = $("platform").onchange = filter;
$("run").oninput = collect;
$("get").onclick = () => submit("track",{repo:value("repo"),run:value("run")});
$("start").onclick = () => submit("start",draft);
$("copy").onclick = () => copy($("command").textContent);
check().then(() => {
  $("repo").value = context.repo;
  $("provider").oninput = () => { $("model").value = ""; };
  $("config").oninput = preview;
  $("fixture").onclick = () => { custom = false; configure(); };
  $("custom").onclick = () => { custom = true; configure(); };
  document.querySelectorAll("[data-kind]").forEach(b => b.onclick = () => mode(b.dataset.kind));
  mode("smoke");
  poll();
  scanStorage();
  return refresh();
}).catch(error);
