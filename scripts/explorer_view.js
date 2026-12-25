/* Draws the path view and the node graphs from explorer_model.js. $, esc, D, Q, cur and render come
   from the page script in scripts/make_report.py. */

let showAll = false;  // shared by the path view and every node graph
// GraphRAG goes from the question to entities and from there to chunks
const lanesFor = c => c === "B" ? ["question", "graph", "chunk", "type", "context", "answer"] : ["question", "chunk", "graph", "type", "context", "answer"];

/* Panels stick to the bottom of the window (explorer_view.css). Start them at the top of their text,
   and move the page only if the panel or the selected box would be out of sight. */
function reveal(panel, chosen) {
  panel.scrollTop = 0;
  const p = panel.getBoundingClientRect(), b = chosen?.getBoundingClientRect();
  if (p.top < 0 || p.bottom > innerHeight) panel.scrollIntoView({ block: "nearest" });
  else if (b && b.bottom > p.top && b.top < p.top) scrollBy(0, b.bottom - p.top + 10);
}

function setShowAll(value, focusFrom) {
  showAll = value;
  render();
  focusFrom?.querySelector("[data-all]")?.focus({ preventScroll: true });
}

function allButton(button, shown, total, scope) {
  const more = total > shown || showAll;
  button.disabled = !more;
  button.textContent = !more ? `All ${total} shown` : showAll ? "Show the short view" : `Show everything (${total} ${scope})`;
  button.onclick = () => setShowAll(!showAll, button.closest(".card,.gpanel"));
}

const linkTitle = (nodes, l) => `${shorten(nodes.get(l.a).label, 60)} → ${shorten(nodes.get(l.b).label, 60)}`;

/* Panel that explains the selected node or link. `pick` selects something else in the same view. */
function explainPanel(panel, model, c, target, pick) {
  const nodes = new Map(model.nodes.map(n => [n.id, n]));
  const sourceChips = src => src.length ? `<div class="chips"><span class="small muted">Read a source chunk:</span>${src.slice(0, 12).map(x => `<button data-chunk="${x}">${x}</button>`).join("")}${src.length > 12 ? `<span class="small muted">and ${src.length - 12} more</span>` : ""}</div>` : "";
  let h;
  if (target.chunk) {
    const a = art(target.chunk);
    h = `<h4>${target.chunk}: ${esc(a.t)}</h4><p class="small muted">${esc(a.o)} · ${a.d} · ${a.c}</p><pre>${esc(D.chunks[target.chunk].t)}</pre>`;
  } else if (target.link) {
    const l = target.link;
    h = `<h4>${esc(linkTitle(nodes, l))}</h4><p>${esc(explainLink(D, c, cur.q, l))}</p>`
      + (l.full ? `<details><summary>Full recorded text</summary><pre>${esc(l.full)}</pre></details>` : "") + sourceChips(l.src);
  } else {
    const n = target.node, links = model.links.filter(l => l.a === n.id || l.b === n.id);
    const full = n.kind === "context" ? itemText(D.rows[c + "|" + cur.q].items.find(it => it.id === n.item)) : n.full;
    h = `<h4>${esc(shorten(n.full && n.kind !== "chunk" && n.kind !== "answer" && c !== "B" ? n.full : n.label, 300))}</h4><p>${esc(explainNode(D, c, n))}</p>`
      + (full && full !== n.label ? `<details><summary>Full text</summary><pre>${esc(full)}</pre></details>` : "")
      + (links.length ? `<details ${links.length <= 12 ? "open" : ""}><summary>${plural(links.length, "link")}: select one to see how it was made</summary><div class="chips">${links.map(l => {
        const other = nodes.get(l.a === n.id ? l.b : l.a);
        return `<button data-link="${model.links.indexOf(l)}">${l.a === n.id ? "→" : "←"} ${esc(shorten(other.label, 44))}</button>`;
      }).join("")}</div></details>` : "");
  }
  panel.innerHTML = h;
  panel.onclick = e => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.link) pick({ link: model.links[Number(b.dataset.link)] });
    else pick({ chunk: b.dataset.chunk });
    panel.focus({ preventScroll: true });
  };
}

/* ---- path view ------------------------------------------------------------------------------ */

function boxHtml(n, c) {
  const tags = [], cls = ["box"];
  let sub = "";
  if (n.lane === "chunk") {
    const score = n.rank ? `rank ${n.rank} · ${n.rerank != null ? `rerank ${n.rerank.toFixed(3)}` : c === "A+" ? "not reranked" : n.cos.toFixed(3)}` : n.sim != null ? `similarity ${n.sim.toFixed(3)}` : "";
    sub = `${esc(n.outlet)}${score ? "<br>" + score : ""}`;
    tags.push(`<i${n.ctx ? ' class="s"' : ""}>${chunkStatus(c, n)}</i>`);
    if (n.state !== "failed" && failedNote(D, c, n.chunk)) tags.push("<i>extraction failed</i>");
    cls.push(n.state === "source" ? "src" : n.ctx ? "" : "out");
  } else if (n.lane === "graph") {
    sub = n.kind === "endpoint" ? `named by ${n.item}` : n.kind === "report" ? "community report" : n.kind === "meta" ? `metadata · ${n.sim.toFixed(3)}` : n.sim != null ? `similarity ${n.sim.toFixed(3)}` : "similarity not recorded";
    tags.push(n.ctx ? '<i class="s">sent</i>' : "<i>not sent</i>");
    if (!n.ctx) cls.push("out");
  } else if (n.lane === "type") {
    sub = n.kind === "metatype" ? "from data fields" : c === "C-free" ? "free type" : "ontology type";
  } else if (n.lane === "context") {
    sub = `[${esc(n.item)}]${n.rel ? " " + esc(shorten(n.rel, 26)) : ""}`;
    if (n.cited) tags.push('<i class="c">cited</i>');
    if (n.text) tags.push(n.repeat > 1 ? `<i>chunk text, copy ${n.repeat}</i>` : "<i>chunk text</i>");
  } else if (n.lane === "answer") {
    sub = `<b class="v-${n.key}">${n.mark} ${n.word}</b>`;
  } else sub = "Select to read";
  if (n.gold) { tags.push('<i class="g">gold evidence</i>'); cls.push("gold"); }
  const label = n.lane === "answer" ? shorten(n.label, 90) : shorten(n.label, 58);
  return `<button class="${cls.join(" ")}" data-n="${esc(n.id)}" aria-pressed="false" title="${esc(shorten(n.kind === "chunk" ? n.title : n.label, 200))}"><b>${esc(label)}</b><span>${sub}</span>${tags.length ? `<div>${tags.join("")}</div>` : ""}</button>`;
}

function orderNodes(nodes, links) {
  const by = lane => nodes.filter(n => n.lane === lane), pos = new Map();
  const place = ns => ns.forEach((n, i) => pos.set(n.id, i / Math.max(1, ns.length - 1)));
  const last = n => n.state === "source" ? 1 : 0;
  const chunk = by("chunk").sort((a, b) => (a.rank ?? 0) - (b.rank ?? 0) || last(a) - last(b) || b.ctx - a.ctx || b.gold - a.gold || (b.sim ?? 0) - (a.sim ?? 0));
  place(chunk);
  // put each box near the ones it is linked to, so that fewer lines cross
  const near = lane => {
    const ns = by(lane), mean = new Map(ns.map(n => {
      const p = links.flatMap(l => l.b === n.id ? [l.a] : l.a === n.id ? [l.b] : []).filter(x => pos.has(x)).map(x => pos.get(x));
      return [n.id, p.length ? p.reduce((s, x) => s + x, 0) / p.length : 1];
    }));
    ns.sort((a, b) => mean.get(a.id) - mean.get(b.id));
    place(ns);
    return ns;
  };
  return { question: by("question"), chunk, graph: near("graph"), type: near("type"), context: by("context").sort((a, b) => a.pos - b.pos), answer: by("answer") };
}

function linkPath(a, b, laneA, laneB) {
  const f = x => x.toFixed(1);
  if (laneA === laneB) {
    const x = Math.max(a.right, b.right), y1 = a.top + a.height / 2, y2 = b.top + b.height / 2;
    return `M${f(x)} ${f(y1)}C${f(x + 26)} ${f(y1)} ${f(x + 26)} ${f(y2)} ${f(x)} ${f(y2)}`;
  }
  if (laneB.top >= laneA.bottom || laneA.top >= laneB.bottom) {
    if (laneA.top > laneB.top) [a, b] = [b, a];
    const x1 = a.left + a.width / 2, x2 = b.left + b.width / 2, m = (a.bottom + b.top) / 2;
    return `M${f(x1)} ${f(a.bottom)}C${f(x1)} ${f(m)} ${f(x2)} ${f(m)} ${f(x2)} ${f(b.top)}`;
  }
  if (a.left > b.left) [a, b] = [b, a];
  const y1 = a.top + a.height / 2, y2 = b.top + b.height / 2, m = (a.right + b.left) / 2;
  return `M${f(a.right)} ${f(y1)}C${f(m)} ${f(y1)} ${f(m)} ${f(y2)} ${f(b.left)} ${f(y2)}`;
}

function drawLinks(box, lanesOf, links) {
  const o = box.getBoundingClientRect();
  const rect = el => { const r = el.getBoundingClientRect(); return { left: r.left - o.left, right: r.right - o.left, top: r.top - o.top, bottom: r.bottom - o.top, width: r.width, height: r.height }; };
  const boxes = new Map([...box.querySelectorAll("[data-n]")].map(el => [el.dataset.n, rect(el)]));
  const lanes = Object.fromEntries([...box.querySelectorAll("[data-lane]")].map(el => [el.dataset.lane, rect(el)]));
  const order = lanesFor(cur.c).reduce((m, l, i) => ({ ...m, [l]: i }), {});
  let lines = "", hits = "";
  links.forEach((l, i) => {
    const la = lanesOf.get(l.a), lb = lanesOf.get(l.b), d = linkPath(boxes.get(l.a), boxes.get(l.b), lanes[la], lanes[lb]);
    const far = Math.abs(order[la] - order[lb]) > 1;
    lines += `<path class="ln${l.ctx || l.kind === "type" ? "" : " off"}${far ? " far" : ""}" d="${d}" data-l="${i}"/>`;
    hits += `<path class="hit" d="${d}" data-l="${i}"/>`;
  });
  box.querySelector("svg").innerHTML = lines + hits;
}

function countLine(model, row, c) {
  const n = lane => model.nodes.filter(x => x.lane === lane), shown = xs => `${showAll ? xs.length : xs.filter(x => x.core).length} of ${xs.length}`;
  const parts = [`${shown(n("chunk"))} chunks`];
  if (!isVector(c)) parts.push(`${shown(n("graph"))} graph nodes`);
  if (c.startsWith("C")) parts.push(`${shown(n("type"))} types`);
  parts.push(`${shown(n("context"))} context items`);
  const lines = c.startsWith("C") ? ` ${n("context").length} of the ${row.graph.e.length} lines in the selected subgraph were sent.`
    : isVector(c) ? ` ${n("context").length} of ${D.chunk_ids.length} ranked chunks were sent. “Everything” covers the top 20, every chunk sent and every gold chunk.` : "";
  const sent = n("context"), first = sent.filter(x => x.core).length;
  const view = showAll ? "This is everything the page holds for this path."
    : first < sent.length ? `This short view shows ${first} of the ${sent.length} lines sent, including every cited line, and the gold evidence.`
      : "The part that reached the context comes first, with the gold evidence.";
  return `Showing ${parts.join(", ")}. ${view}${lines}`;
}

function factsHtml(model, row, q) {
  if (!q.facts.length) return `<p class="small muted">Null question: no evidence exists, and the expected answer is “Insufficient information”.</p>`;
  const state = q.gold.map(cid => `${cid}: ${goldStatus(D, cur.c, model.nodes, cid)}`).join(" · ");
  const note = i => factNote(row, i) ? ` <span class="note">${esc(factNote(row, i))}</span>` : "";
  return `<details open><summary class="small"><b>Evidence facts</b> (gold chunks: ${esc(state)})</summary>${q.facts.map((f, i) => `<div class="fact"><b class="${row.facts_reached[i] ? "v-ok" : "v-no"}">${row.facts_reached[i] ? "✓ in context" : "✗ not in context"}</b> <span class="muted">[${f.doc} · ${esc(D.articles[f.doc].o)}]</span> ${esc(f.f)}${note(i)}</div>`).join("")}</details>`;
}

function strip() {
  const q = Q[cur.q];
  $("#strip").innerHTML = D.conds.map(c => {
    const r = D.rows[c + "|" + cur.q], v = verdictOf(r, q), e = evidenceCount(r);
    return `<button data-c="${c}" aria-pressed="${c === cur.c}"><b>${c}</b><span class="v-${v.key}">${v.mark} ${v.word}</span><br><span class="muted">${e.of ? `evidence facts ${e.got}/${e.of}` : "no evidence expected"}</span></button>`;
  }).join("");
  $("#strip").onclick = e => {
    const b = e.target.closest("button");
    if (!b) return;
    cur.c = b.dataset.c;
    render();
    $(`#strip [data-c="${cur.c}"]`).focus({ preventScroll: true });
  };
}

function pathView() {
  const c = cur.c, q = Q[cur.q], row = D.rows[c + "|" + cur.q], model = buildPath(D, c, cur.q);
  const nodes = model.nodes.filter(n => showAll || n.core), links = model.links.filter(l => showAll || l.core);
  const lanesOf = new Map(nodes.map(n => [n.id, n.lane])), ordered = orderNodes(nodes, links), box = $("#lanes");
  $("#ptitle").textContent = `How ${c} got from ${cur.q} to its answer`;
  $("#pcount").textContent = countLine(model, row, c);
  allButton($("#path [data-all]"), model.nodes.filter(n => n.core).length, model.nodes.length, "boxes");
  const info = { question: { title: "Question", note: "" }, ...model.lanes, context: { title: "Context", note: "Items sent, in order." }, answer: { title: "Answer", note: "" } };
  box.classList.toggle("entityfirst", c === "B");
  box.innerHTML = lanesFor(c).map(lane => `<div class="lane" data-lane="${lane}" style="grid-area:${lane}"><h4>${info[lane].title}</h4>${info[lane].note && ordered[lane].length ? `<p>${esc(info[lane].note)}</p>` : ""}${ordered[lane].map(n => boxHtml(n, c)).join("") || `<div class="none">${esc(info[lane].note)}</div>`}</div>`).join("") + '<svg aria-hidden="true"></svg>';
  drawLinks(box, lanesOf, links);

  const show = target => {
    const on = target.link ? new Set([target.link]) : target.node ? new Set(links.filter(l => l.a === target.node.id || l.b === target.node.id)) : null;
    if (on) {
      box.querySelectorAll(".ln").forEach(el => el.classList.toggle("on", on.has(links[Number(el.dataset.l)])));
      const ends = target.link ? [target.link.a, target.link.b] : [target.node.id];
      box.querySelectorAll("[data-n]").forEach(el => { const hit = ends.includes(el.dataset.n); el.classList.toggle("on", hit); el.setAttribute("aria-pressed", hit); });
    }
    explainPanel($("#how"), model, c, target, select);
  };
  const select = target => {
    show(target);
    reveal($("#how"), target.node && box.querySelector(".box.on"));
  };
  box.onclick = e => {
    const n = e.target.closest("[data-n]"), l = e.target.closest("[data-l]");
    if (n) select({ node: model.nodes.find(x => x.id === n.dataset.n) });
    else if (l) select({ link: links[Number(l.dataset.l)] });
  };
  show(openingTarget(model, nodes, links));
  $("#facts").innerHTML = factsHtml(model, row, q);
}

function pathTab() {
  $("#pq").innerHTML = `<b>${cur.q}</b> ${esc(Q[cur.q].q)} <span class="muted small">Gold answer: ${esc(Q[cur.q].a)}</span>`;
  strip();
  pathView();
  const right = cur.c.startsWith("C") ? cur.c : "C";
  $("#gintro").textContent = graphIntro(D, right);
  drawGraph($("#pgB"), "B");
  drawGraph($("#pgC"), right);
  $("#plots").classList.toggle("one", !isVector(cur.c));
  $("#pgdoc").hidden = !isVector(cur.c);
  if (isVector(cur.c)) drawGraph($("#pgdoc"), cur.c);
  space($("#pspace"), $("#pspacenote"));
}

/* ---- node graphs ---------------------------------------------------------------------------- */

/* Fruchterman-Reingold with cooling and gentle gravity, from a fixed start, so a graph always looks
   the same. Positions carry no meaning. */
function layout(N, E, W, H) {
  const P = 26, k = Math.sqrt((W - 2 * P) * (H - 2 * P) / Math.max(1, N.length)) * 0.75;
  N.forEach((n, i) => { const a = 2.399963 * i, r = 12 * Math.sqrt(i + 1); n.x = W / 2 + r * Math.cos(a); n.y = H / 2 + r * Math.sin(a); });
  let temp = W / 8;
  for (let it = 0; it < 300; it++) {
    for (const a of N) a.dx = a.dy = 0;
    for (let i = 0; i < N.length; i++) for (let j = i + 1; j < N.length; j++) {
      const a = N[i], b = N[j], dx = a.x - b.x, dy = a.y - b.y, f = k * k / (dx * dx + dy * dy + 0.01);
      a.dx += dx * f; a.dy += dy * f; b.dx -= dx * f; b.dy -= dy * f;
    }
    for (const [a, b] of E) {
      const dx = a.x - b.x, dy = a.y - b.y, f = Math.hypot(dx, dy) / k;
      a.dx -= dx * f; a.dy -= dy * f; b.dx += dx * f; b.dy += dy * f;
    }
    for (const a of N) {
      // strong enough to hold unconnected parts inside the frame instead of along its border
      a.dx += (W / 2 - a.x) * 2.6 * H / W; a.dy += (H / 2 - a.y) * 2.6 * W / H;
      const d = Math.hypot(a.dx, a.dy) + 0.01, s = Math.min(d, temp) / d;
      a.x = Math.max(P, Math.min(W - P, a.x + a.dx * s)); a.y = Math.max(P, Math.min(H - P, a.y + a.dy * s));
    }
    temp = Math.max(0.5, temp * 0.975);
  }
}

const measure = document.createElement("canvas").getContext("2d");
measure.font = "11.5px system-ui, sans-serif";

/* Labels never overlap a node or another label. Nodes in the context go first and may move their
   label further out, joined by a thin line; other labels are left out when there is no room. */
function placeLabels(N, W, H) {
  const taken = N.map(n => [n.x - 9, n.y - 9, n.x + 9, n.y + 9]);
  const free = r => r[0] >= 2 && r[1] >= 2 && r[2] <= W - 2 && r[3] <= H - 2 && taken.every(t => r[2] < t[0] || r[0] > t[2] || r[3] < t[1] || r[1] > t[3]);
  const labels = [];
  let hidden = 0;
  for (const n of N.slice().sort((a, b) => b.ctx - a.ctx || b.gold - a.gold)) {
    const text = graphLabel(n), w = measure.measureText(text).width + 3, h = 14;
    let spot = null;
    for (let ring = 0; ring < (n.ctx || n.gold ? 14 : 2) && !spot; ring++) {
      const d = 11 + ring * 11;
      const tries = [[n.x + d, n.y - h / 2], [n.x - d - w, n.y - h / 2], [n.x - w / 2, n.y - d - h], [n.x - w / 2, n.y + d],
        [n.x + d * 0.7, n.y + d * 0.7], [n.x - d * 0.7 - w, n.y + d * 0.7], [n.x + d * 0.7, n.y - d * 0.7 - h], [n.x - d * 0.7 - w, n.y - d * 0.7 - h]];
      const at = tries.find(([x, y]) => free([x, y, x + w, y + h]));
      if (at) spot = { n, text, x: at[0], y: at[1], w, h, far: ring > 0 };
    }
    if (!spot && (n.ctx || n.gold)) {
      let best = Infinity;
      for (let y = 2; y < H - h; y += 7) for (let x = 2; x < W - w; x += 12) {
        const d = Math.hypot(x + w / 2 - n.x, y + h / 2 - n.y);
        if (d < best && free([x, y, x + w, y + h])) { best = d; spot = { n, text, x, y, w, h, far: true }; }
      }
    }
    if (spot) { labels.push(spot); taken.push([spot.x, spot.y, spot.x + w, spot.y + h]); } else hidden++;
  }
  return { labels, hidden };
}

function graphLabel(n) {
  if (n.kind === "chunk") return n.label;
  if (n.kind === "article") return shorten(n.label, 34);
  return shorten(n.label, 24) + (n.type ? ` · ${shorten(n.type, 16)}` : "");
}

function shape(n) {
  const at = `transform="translate(${n.x.toFixed(1)} ${n.y.toFixed(1)})"`;
  const fill = n.kind === "chunk" ? (n.ctx ? "#257de0" : "#b9cfeb") : n.kind === "meta" ? (n.ctx ? "#8a5cc2" : "#d9cbee") : n.kind === "article" ? "#fff" : n.ctx ? "#118a7e" : "#bfe0dc";
  const line = `fill="${fill}" stroke="${n.gold ? "#d9560f" : n.kind === "article" ? "#555" : "#fff"}" stroke-width="${n.gold ? 3 : 1.4}" class="shape" ${at}`;
  if (n.kind === "chunk") return `<rect x="-6.5" y="-6.5" width="13" height="13" rx="2" ${line}/>`;
  if (n.kind === "meta") return `<path d="M0 -8L8 0L0 8L-8 0Z" ${line}/>`;
  if (n.kind === "article") return `<rect x="-6" y="-8" width="12" height="16" rx="1" ${line}/>`;
  return `<circle r="7" ${line}/>`;
}

function graphCountText(model, c) {
  const t = graphCounts(model), s = graphCounts({ nodes: model.nodes.filter(n => showAll || n.core), links: model.links.filter(l => showAll || l.core) });
  const part = (key, one, many) => t[key] ? [showAll || s[key] === t[key] ? `${t[key]} ${t[key] === 1 ? one : many}` : `${s[key]} of ${t[key]} ${many}`] : [];
  if (isVector(c)) return [...part("articles", "article", "articles"), ...part("chunks", "chunk", "chunks")].join(", ") + " shown.";
  const parts = [...part("entities", "entity", "entities"), ...part("metadata", "metadata node", "metadata nodes"), ...part("chunks", "chunk", "chunks"),
    ...part("relations", "relation", "relations"), ...part("sourceLinks", "source link", "source links"), ...part("metadataLinks", "metadata link", "metadata links")];
  const notes = [];
  if (c === "B" && !t.relations) notes.push("No relationship item is recorded for this question in B.");
  if (c === "C-nochunk") notes.push("C-nochunk has no chunk nodes, so there are no source links to draw. Select a relation to see its source chunk.");
  return parts.join(", ") + ". " + notes.join(" ");
}

function drawGraph(box, c) {
  const model = buildGraph(D, c, cur.q), nodes = model.nodes.filter(n => showAll || n.core), links = model.links.filter(l => showAll || l.core);
  box.innerHTML = `<div class="cardhead"><h3>${esc(model.title)}</h3><button class="act" data-all></button></div>
<p class="small muted">${esc(model.about || "Retrieved chunks and the articles they come from. This condition has no knowledge graph.")}</p>
<p class="counts"><b>${esc(graphCountText(model, c))}</b></p><div class="stage"></div><p class="small muted hiddenlabels"></p><div class="how" tabindex="-1" aria-live="polite"><p class="muted">Select a node or a line to see what it is and how it was made.</p></div>`;
  allButton(box.querySelector("[data-all]"), model.nodes.filter(n => n.core).length, model.nodes.length, "nodes");
  const stage = box.querySelector(".stage"), W = Math.max(300, stage.clientWidth), H = Math.round(Math.max(360, Math.min(1500, nodes.length * 11500 / W)));
  const at = new Map(nodes.map(n => [n.id, n]));
  layout(nodes, links.map(l => [at.get(l.a), at.get(l.b)]), W, H);
  const { labels, hidden } = placeLabels(nodes, W, H), f = x => x.toFixed(1);
  const lines = cls => links.map((l, i) => {
    const a = at.get(l.a), b = at.get(l.b), dash = l.kind === "extracted" || l.kind === "contains" ? " dash" : l.kind === "metadata" ? " dots" : "";
    const sent = l.ctx && (!dash || (a.ctx && b.ctx));  // an entity can be sent without its source chunk
    return `<line class="${cls}${cls === "gl" ? dash + (sent ? " sent" : "") : ""}" x1="${f(a.x)}" y1="${f(a.y)}" x2="${f(b.x)}" y2="${f(b.y)}" data-l="${i}"/>`;
  }).join("");
  const top = Math.min(...nodes.map(n => n.y - 14), ...labels.map(l => l.y - 6)), bottom = Math.max(...nodes.map(n => n.y + 14), ...labels.map(l => l.y + l.h + 6));
  stage.innerHTML = `<svg viewBox="0 ${f(top)} ${W} ${f(bottom - top)}" role="group" aria-label="${esc(model.title)}">${lines("gl")}${lines("gh")}`
    + labels.filter(l => l.far).map(l => `<line class="lead" x1="${f(l.n.x)}" y1="${f(l.n.y)}" x2="${f(Math.max(l.x, Math.min(l.n.x, l.x + l.w)))}" y2="${f(Math.max(l.y, Math.min(l.n.y, l.y + l.h)))}"/>`).join("")
    + nodes.map((n, i) => `<g class="gn" tabindex="0" role="button" data-i="${i}" aria-label="${esc(`${n.kind} ${shorten(n.label, 80)}${n.gold ? ", gold evidence" : ""}${n.ctx ? ", in the context" : ", not sent"}`)}">${shape(n)}</g>`).join("")
    + labels.map(l => `<text class="${l.n.ctx ? "sent" : ""}" x="${f(l.x)}" y="${f(l.y + 11)}">${esc(l.text)}</text>`).join("") + "</svg>";
  box.querySelector(".hiddenlabels").textContent = (hidden ? `${plural(hidden, "label")} left out for lack of room; hover, focus or select a node to read it. ` : "") + `Positions carry no meaning. ${model.note || ""}`;

  const svg = stage.firstChild;
  const select = target => {
    svg.querySelectorAll(".gl").forEach(el => el.classList.toggle("on", target.link === links[Number(el.dataset.l)]));
    svg.querySelectorAll(".gn").forEach(el => el.classList.toggle("on", target.node === nodes[Number(el.dataset.i)]));
    explainPanel(box.querySelector(".how"), model, c, target, select);
    reveal(box.querySelector(".how"), target.node && svg.querySelector(".gn.on"));
  };
  const hit = e => {
    const n = e.target.closest(".gn"), l = e.target.closest(".gh");
    return n ? { node: nodes[Number(n.dataset.i)] } : l ? { link: links[Number(l.dataset.l)] } : null;
  };
  const tipFor = (t, x, y) => showTip({ clientX: x, clientY: y }, t.node ? `<b>${esc(shorten(t.node.label, 200))}</b><br>${esc(t.node.kind === "chunk" ? t.node.title : t.node.type || t.node.kind)}` : `<b>${esc(linkTitle(at, t.link))}</b><br>${esc(t.link.rel || "source link")}`);
  svg.onclick = e => { const t = hit(e); if (t) select(t); };
  svg.onkeydown = e => { const t = hit(e); if (t && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); select(t); } };
  svg.onmousemove = e => { const t = hit(e); if (t) tipFor(t, e.clientX, e.clientY); else hideTip(); };
  svg.onmouseleave = hideTip;
  svg.addEventListener("focusin", e => { const t = hit(e), r = e.target.getBoundingClientRect(); if (t) tipFor(t, r.right, r.bottom); });
  svg.addEventListener("focusout", hideTip);
}
