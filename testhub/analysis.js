"use strict";

const goals = {yes:"已达成", partly:"部分达成", no:"未达成"};
const sources = {log:"执行日志", inferred:"旧记录推断", trace:"轨迹步骤", report:"报告填写"};
const measures = {
  taken:"采集截图", distinct:"不同页面状态", unread:"无法读取", actionsWithNoEffect:"操作后状态未变",
  longestWithNothingNew:"最长连续无新状态", crashes:"崩溃", notResponding:"无响应",
  replayed:"有效回放轨迹", broken:"未复现原结果"
};
const adverse = new Set(["count","unread","actionsWithNoEffect","longestWithNothingNew","crashes","notResponding","broken"]);
const shown = n => n == null ? "—" : Array.isArray(n) ? n.join(" / ") : String(Number(n.toFixed(2)));
function qualityPanel(row) {
  const q = row.quality;
  const block = node("section","","quality");
  const title = node("div","","line");
  const warning = problem(row) || (q.verified === false ? "回执未确认" : "");
  title.append(node("b","测试质量分析"),node("span",warning || (row.status ? "执行完成" : "未记录结束状态"),
    "badge " + (warning ? "warn" : row.status ? "" : "gray")));
  const list = node("dl","");
  function item(label, val, warn = false) {
    const pair = node("div","");
    pair.append(node("dt",label),node("dd",val,warn ? "risk" : ""));
    list.append(pair);
  }
  item("已保存截图",q.saved);
  if (q.goal) item("目标",goals[q.goal]);
  if (q.source) item("操作 · " + sources[q.source],q.actions);
  for (const [key,label] of Object.entries(measures)) {
    if (q[key] != null && !(key === "broken" && !q.replayed))
      item(label,q[key],q[key] > 0 && adverse.has(key));
  }
  block.append(title,list);
  if (q.taken == null) block.append(node("small","缺少页面状态统计，无法判断覆盖情况和重复操作。"));
  else if (q.taken !== q.saved) block.append(node("small","采集数量与留存截图数量不同，请核对截图。"));
  if (q.source === "trace") block.append(node("small","轨迹步骤包括启动应用等操作。"));
  return block;
}

let pickedRuns = [], comparisonVersion = 0;
function selectableRun(id, button) {
  const wrapper = node("div","","selectable");
  const box = document.createElement("input");
  box.type = "checkbox";
  box.setAttribute("aria-label","选择记录 " + id);
  box.value = id;
  box.checked = pickedRuns.includes(id);
  box.disabled = !box.checked && pickedRuns.length >= 2;
  box.onchange = () => {
    if (box.checked) pickedRuns.push(id);
    else pickedRuns = pickedRuns.filter(key => key !== id);
    syncSelection();
  };
  wrapper.append(box,button);
  return wrapper;
}
function syncSelection() {
  pickedRuns = pickedRuns.filter(id => runs.some(r => r.id === id));
  const picked = $("picked");
  picked.replaceChildren();
  if (!pickedRuns.length) picked.append(node("small","勾选两条记录进行对比，先选基准 A，再选 B。"));
  pickedRuns.forEach((id,i) => {
    const remove = node("button",(i ? "B · " : "A · ") + id + " ×");
    remove.setAttribute("aria-label","移除所选记录 " + id);
    remove.onclick = () => {
      pickedRuns = pickedRuns.filter(key => key !== id);
      syncSelection();
    };
    picked.append(remove);
  });
  $("compareSelected").disabled = pickedRuns.length !== 2;
  for (const box of $("all").querySelectorAll("input")) {
    box.checked = pickedRuns.includes(box.value);
    box.disabled = !box.checked && pickedRuns.length >= 2;
  }
}
function selectPair(a, b) {
  $("baseRun").value = a;
  $("nextRun").value = b;
  renderComparison();
}
async function openComparison() {
  const request = ++comparisonVersion;
  const previous = [value("baseRun"),value("nextRun")];
  const chosenPair = pickedRuns.length === 2 ? [...pickedRuns] : previous;
  $("comparison").replaceChildren();
  $("matchNote").textContent = "正在读取历史记录…";
  $("selectors").hidden = true;
  try {
    await refresh();
    if (request !== comparisonVersion) return;
    if (runs.length < 2) {
      $("matchNote").textContent = "本机至少需要两条历史记录。可先在「新建测试」中发起或接入任务。";
      return;
    }
    for (const id of ["baseRun","nextRun"]) {
      $(id).replaceChildren(...runs.map(run => new Option(run.id + " · " + runLabel(run),run.id)));
    }
    $("selectors").hidden = false;
    const [a,b] = chosenPair.map(id => runs.find(r => r.id === id));
    if (a && b && a !== b) selectPair(a.id,b.id);
    else {
      const latest = runs[0];
      const base = runs.slice(1).find(r => r.rows.some(x => x.name && x.platform &&
        latest.rows.some(y => y.name === x.name && y.platform === x.platform)));
      selectPair((base || runs[1]).id,latest.id);
    }
  } catch(e) {
    if (request === comparisonVersion) $("matchNote").textContent = "读取失败，请重新打开版本对比。" + e.message;
  }
}
function runLabel(run) {
  const people = run.rows.map(r => [labels[r.platform],r.name].filter(Boolean).join(" ")).filter(Boolean);
  return people.join("、") || "仅摘要或运行状态";
}
function metricChange(key, a, b, comparable) {
  if (!comparable || a == null || b == null || Array.isArray(a)) return node("span","—","delta");
  const diff = Number((b - a).toFixed(2));
  const good = key === "score" ? diff > 0 : diff < 0;
  const tone = diff && (key === "score" || adverse.has(key)) ? (good ? " better" : " worse") : "";
  return node("span",diff === 0 ? "持平" : (diff > 0 ? "+" : "") + shown(diff),"delta" + tone);
}
function highlights(data) {
  const wrap = node("div","","highlights");
  for (const [key,title] of Object.entries({score:"平均评分 / 10",count:"疑似问题总数",actions:"操作次数中位数",saved:"已保存截图"})) {
    const a = data.a.metrics[key], b = data.b.metrics[key];
    const card = node("div","","card");
    const top = node("div","","line");
    top.append(node("span",title),metricChange(key,a,b,data.complete && (key !== "actions" || sameSources(data))));
    const values = node("div","","abValues");
    values.append(node("span",shown(a)),node("i","→"),node("strong",shown(b)));
    card.append(top,values);
    wrap.append(card);
  }
  return wrap;
}
function sameSources(data) {
  const types = new Set([data.a,data.b].flatMap(side =>
    side.people.filter(p => p.matched).map(p => p.quality?.source)));
  return types.size === 1;
}
function qualityComparison(data) {
  const card = node("div","","card comparisonTable");
  card.append(node("h2","测试质量分析"));
  const table = node("table","");
  function line(cells,header=false) {
    const tr = node("tr","");
    cells.forEach((v,i) => {
      const cell = node(header || !i ? "th" : "td","");
      cell.append(v);
      tr.append(cell);
    });
    table.append(tr);
  }
  line(["指标","A · 基准","B · 对比","B − A"],true);
  for (const [key,title] of Object.entries({goals:"目标达成 / 部分 / 未达成",levels:"阻塞 / 严重 / 一般 / 外观", ...measures})) {
    const a = data.a.metrics[key], b = data.b.metrics[key];
    if (a == null && b == null) continue;
    if (key === "broken" && !data.a.metrics.replayed && !data.b.metrics.replayed) continue;
    line([title,shown(a),shown(b),metricChange(key,a,b,data.complete)]);
  }
  if (table.rows.length > 1) card.append(table);
  else card.append(node("p","缺少完整的质量指标，请查看下方各测试员的记录。"));
  card.append(node("small","不同页面状态按测试员分别计数后相加，无法据此推算整个应用的覆盖率。最长连续无新状态取最大值。"));
  if (!sameSources(data) && data.shared) card.append(node("small","操作次数的来源不同或不完整，未计算操作增减。"));
  if (data.a.metrics.taken == null || data.b.metrics.taken == null)
    card.append(node("small","部分记录没有采集页面状态，无法比较页面覆盖情况和无效操作。"));
  return card;
}
function peopleComparison(data) {
  const block = node("div","","card");
  block.append(node("h2","测试员明细"));
  const pairs = new Map();
  for (const side of ["a","b"]) {
    for (const person of data[side].people) {
      const key = person.matched ? person.platform + "/" + person.name : Symbol();
      if (!pairs.has(key)) pairs.set(key,{});
      pairs.get(key)[side] = person;
    }
  }
  for (const pair of pairs.values()) {
    const person = pair.a || pair.b;
    const line = node("div","","personPair");
    const title = [labels[person.platform],person.name].filter(Boolean).join(" · ") || "未记录测试员";
    line.append(node("b",title + (person.matched ? "" : "（未配对）")));
    for (const side of ["a","b"]) {
      const p = pair[side];
      const box = node("div","","personSide");
      box.append(node("b",side.toUpperCase()));
      if (p) {
        const q = p.quality;
        box.append(node("span","评分 " + shown(p.score) + " · 问题 " + shown(p.count)));
        if (q?.source) box.append(node("small",sources[q.source] + " · " + q.actions + " 步"));
        if (q?.goal) box.append(node("small","目标" + goals[q.goal]));
        if (problem(p)) box.append(node("small",problem(p),"risk"));
        else if (q?.verified != null) box.append(node("small",q.verified ? "回执校验通过" : "回执未确认"));
      } else box.append("—");
      line.append(box);
    }
    block.append(line);
  }
  if (!pairs.size) block.append(node("p","仅有摘要，没有测试员明细。"));
  return block;
}
function issueChanges(data) {
  const block = node("div","","card changes");
  block.append(node("h2","问题差异"));
  if (!data.issues) {
    block.append(node("p",data.shared ? "报告缺失、执行异常或标题不完整，暂不判断问题变化。" : "没有共同测试员，无法判断问题变化。"));
    return block;
  }
  block.append(node("small","按标题合并，忽略大小写和多余空白。仅一侧出现的问题需结合截图确认，改写标题也会导致差异。"));
  for (const [key,label] of Object.entries({onlyB:"仅 B 出现",onlyA:"仅 A 出现",both:"两次都有"})) {
    const items = data.issues[key];
    const group = node("details","");
    group.open = items.length > 0 && key !== "both";
    const summary = node("summary",label);
    summary.append(node("span",items.length,"badge " + (items.length && key === "onlyB" ? "warn" : "gray")));
    group.append(summary);
    if (!items.length) group.append(node("p","没有此类问题。"));
    for (const issue of items) {
      const line = node("div","","difference");
      line.append(node("b",issue.title));
      for (const side of ["a","b"]) {
        for (const evidence of issue[side]) {
          const row = node("div","","evidence");
          row.append(node("b",side.toUpperCase() + " · " + evidence.name),
            node("span",Object.hasOwn(levels,evidence.severity) ? levels[evidence.severity] : "未分级","badge gray"));
          for (const id of evidence.screens) row.append(shot("runs/" + data[side].id + "/" + evidence.index,id));
          line.append(row);
        }
      }
      group.append(line);
    }
    block.append(group);
  }
  return block;
}
async function renderComparison() {
  const request = ++comparisonVersion;
  const a = value("baseRun"), b = value("nextRun");
  const note = $("matchNote"), content = $("comparison");
  content.replaceChildren();
  note.className = "";
  if (!a || !b || a === b) {
    note.textContent = "请选择两条不同的记录。";
    return;
  }
  if (pickedRuns.length === 2) {
    pickedRuns = [a,b];
    syncSelection();
  }
  for (const [id,other,info,select] of [[a,b,"baseInfo","baseRun"],[b,a,"nextInfo","nextRun"]]) {
    const run = runs.find(r => r.id === id);
    $(info).textContent = new Date(run.time*1000).toLocaleString("zh-CN") + " · " + runLabel(run);
    for (const option of $(select).options) option.disabled = option.value === other;
  }
  note.textContent = "正在对比…";
  try {
    const data = await api("compare/" + a + "/" + b);
    if (request !== comparisonVersion) return;
    const extra = data.a.people.length + data.b.people.length - 2 * data.shared;
    note.className = data.complete && !extra ? "" : "caution";
    note.textContent = data.shared ? "按同平台的 " + data.shared + " 位共同测试员统计。" +
      (extra ? "未配对的 " + extra + " 条记录仅列在明细中。" : "") +
      (data.complete ? "" : "部分报告缺失或执行异常，已停用变化判断。") :
      "无法匹配相同平台和测试员，仅并列显示各次结果。";
    note.textContent += " 请确认测试目标一致。— 表示缺少数据或无法比较。";
    const jump = node("div","","compareJump");
    content.append(highlights(data),jump);
    for (const section of [issueChanges(data),qualityComparison(data),peopleComparison(data)]) {
      const heading = section.querySelector("h2");
      heading.tabIndex = -1;
      const link = node("button",heading.textContent,"link");
      // Keep the local access token in the URL fragment intact.
      link.onclick = () => {
        heading.focus({preventScroll:true});
        section.scrollIntoView({block:"start"});
      };
      jump.append(link);
      content.append(section);
    }
  } catch(e) {
    if (request === comparisonVersion) note.textContent = "无法对比，请重新选择记录。" + e.message;
  }
}
function setupAnalysis() {
  $("chooseHistory").onclick = () => {
    pickedRuns = [];
    syncSelection();
    showPage("history");
  };
  $("compareSelected").onclick = () => showPage("compare");
  $("swap").onclick = () => selectPair(value("nextRun"),value("baseRun"));
  $("baseRun").onchange = $("nextRun").onchange = renderComparison;
  $("openBase").onclick = () => detail(value("baseRun"));
  $("openNext").onclick = () => detail(value("nextRun"));
}
