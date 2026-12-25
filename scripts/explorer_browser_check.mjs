/* Opens results/explorer.html in headless Chromium and checks what a reader sees: every one of the
   560 question x condition pairs, the tabs, old links, keyboard use, and page width.
   Needs Node.js 22+ and a Chromium build; no packages.

   Usage: CHROME=/path/to/chrome node scripts/explorer_browser_check.mjs [screenshot-directory] */
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const page = pathToFileURL(fileURLToPath(new URL("../results/explorer.html", import.meta.url))).href;
const shots = process.argv[2];

function findChrome() {
  if (process.env.CHROME) return process.env.CHROME;
  const root = join(homedir(), ".cache/ms-playwright");
  const builds = existsSync(root) ? readdirSync(root).filter(d => d.startsWith("chromium_headless_shell-")).sort().reverse() : [];
  const found = builds.map(d => join(root, d, "chrome-headless-shell-linux64/chrome-headless-shell")).find(existsSync);
  if (!found) throw new Error("Set CHROME to a Chromium binary.");
  return found;
}

const profile = mkdtempSync(join(tmpdir(), "explorer-check-"));
const chrome = spawn(findChrome(), ["--headless", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
const endpoint = await new Promise((ok, fail) => {
  let log = "";
  chrome.stderr.on("data", d => { log += d; const m = /ws:\/\/[^\s]+/.exec(log); if (m) ok(m[0]); });
  chrome.on("exit", () => fail(new Error(log)));
});
const origin = new URL(endpoint).host;
const failures = [], note = (ok, what) => { console.log(`${ok ? "ok  " : "FAIL"} ${what}`); if (!ok) failures.push(what); };

async function openTab(hash, width = 1200, height = 900) {
  const { webSocketDebuggerUrl } = await (await fetch(`http://${origin}/json/new?about:blank`, { method: "PUT" })).json();
  const ws = new WebSocket(webSocketDebuggerUrl), waiting = new Map(), errors = [], requests = [], events = new Map();
  await new Promise(r => ws.onopen = r);
  let id = 0;
  const send = (method, params = {}) => new Promise((ok, fail) => { waiting.set(++id, { ok, fail }); ws.send(JSON.stringify({ id, method, params })); });
  ws.onmessage = ({ data }) => {
    const m = JSON.parse(data);
    if (m.id) { const w = waiting.get(m.id); waiting.delete(m.id); m.error ? w.fail(new Error(m.error.message)) : w.ok(m.result); return; }
    if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
    if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") errors.push(JSON.stringify(m.params.args));
    if (m.method === "Network.requestWillBeSent") requests.push(m.params.request.url);
    events.get(m.method)?.();
  };
  for (const d of ["Runtime", "Page", "Network"]) await send(`${d}.enable`);
  await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
  const loaded = new Promise(r => events.set("Page.loadEventFired", r));
  await send("Page.navigate", { url: page + hash });
  await loaded;
  const run = async expression => {
    const r = await send("Runtime.evaluate", { expression: `(async()=>{${expression}})()`, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  const key = async (k, code, text) => {
    await send("Input.dispatchKeyEvent", { type: "keyDown", key: k, code: k, windowsVirtualKeyCode: code, text });
    await send("Input.dispatchKeyEvent", { type: "keyUp", key: k, code: k, windowsVirtualKeyCode: code });
  };
  const shot = async (name, selector) => {
    if (!shots) return;
    mkdirSync(shots, { recursive: true });
    const clip = selector === "window" ? undefined : await run(`const r=${selector ? `document.querySelector(${JSON.stringify(selector)}).getBoundingClientRect()` : "document.documentElement.getBoundingClientRect()"};return {x:Math.max(0,r.x+scrollX),y:Math.max(0,r.y+scrollY),width:r.width,height:r.height,scale:1}`);
    const { data } = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: Boolean(clip), clip });
    writeFileSync(join(shots, `${name}.png`), Buffer.from(data, "base64"));
  };
  const click = async (x, y) => {
    for (const type of ["mousePressed", "mouseReleased"]) await send("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1 });
  };
  return { run, key, click, shot, errors, requests, close: () => ws.close() };
}

const state = "return {tab:document.querySelector('nav button.on').dataset.tab,shown:[...document.querySelectorAll('section.on')].map(s=>s.id).join(),q:document.querySelector('#qsel').value,c:document.querySelector('#csel').value,hash:location.hash}";

// Every pair, driven through the page's own menus. Reads the drawn page, not the data.
async function checkPairs(part, parts) {
  const t = await openTab("");
  const r = await t.run(`
    const bad=[],qs=[...$("#qsel").options].map(o=>o.value).filter((_,i)=>i%${parts}===${part}),cs=[...$("#csel").options].map(o=>o.value);let n=0;
    const pick=(sel,v)=>{const s=$(sel);s.value=v;s.dispatchEvent(new Event("change"))};
    for(const q of qs)for(const c of cs){pick("#qsel",q);pick("#csel",c);n++;
      const count=s=>document.querySelectorAll(s).length,say=m=>bad.push(q+" "+c+": "+m);
      for(const lane of ["question","chunk","context","answer"])if(!count('[data-lane="'+lane+'"] .box'))say("empty lane "+lane);
      if(c[0]!=="A"&&!count('[data-lane="graph"] .box'))say("empty graph lane");
      if(c[0]==="A"&&!/does not use a graph/.test($('[data-lane="graph"]').textContent))say("no graph note");
      const unlinked=/Extraction failed for this chunk/.test($("#how").innerText)&&/extraction failed/.test($("#lanes .box.on")?.textContent);
      if(!count("#lanes .ln")||(count("#lanes .ln.on")<1&&!unlinked))say("no links");
      if(/reason (is |was )?not recorded/.test($("#path").innerText))say("says the reason is not recorded");
      if(/NaN|undefined/.test($("#lanes svg").innerHTML+$("#path").innerText))say("NaN or undefined");
      if($("#how").innerText.length<40)say("no explanation");
      if(!count("#pgB .gn")||!count("#pgC .gn")||!count("#pspace circle"))say("empty plot");
      if((c[0]==="A")!==!!count("#pgdoc:not([hidden]) .gn"))say("document view");
      for(const g of ["#pgB","#pgC"]){const T=[...document.querySelectorAll(g+" text")].map(x=>x.getBoundingClientRect());
        for(let i=0;i<T.length;i++)for(let j=i+1;j<T.length;j++)if(T[i].left<T[j].right-2&&T[j].left<T[i].right-2&&T[i].top<T[j].bottom-3&&T[j].top<T[i].bottom-3)say("labels overlap in "+g);
        const sent=document.querySelectorAll(g+' .gn[aria-label$=", in the context"]').length,named=document.querySelectorAll(g+" text.sent").length;
        if(sent!==named)say(g+" labels "+named+" of "+sent+" sent nodes")}
      if(qs.indexOf(q)%8===0){const short=count("#lanes .box");const total=buildPath(D,c,q).nodes.length;
        if($("#path [data-all]").disabled!==(short===total))say("show everything button does not match the hidden boxes");
        $("#path [data-all]").click();
        if(count("#lanes .box")!==total)say("show everything draws "+count("#lanes .box"));
        $("#path [data-all]").click();if(count("#lanes .box")!==short)say("short view does not come back")}
    }
    return {n,bad}`);
  t.close();
  return { ...r, errors: t.errors, requests: t.requests };
}

async function checkTabsAndLinks() {
  for (const [hash, tab, q, c] of [["", "path", null, "C"], ["#tab=trace&q=m07&c=B", "trace", "m07", "B"], ["#tab=space&q=m15&c=A%2B", "space", "m15", "A+"],
    ["#tab=graph&q=m36&c=C%2Bmeta", "graph", "m36", "C+meta"], ["#tab=timeline&q=m02&c=C-free", "timeline", "m02", "C-free"], ["#tab=graph&q=m07&c=A+", "graph", "m07", "A+"]]) {
    const t = await openTab(hash), s = await t.run(state);
    note(s.tab === tab && s.shown === tab && (!q || s.q === q) && s.c === c && !t.errors.length, `link "${hash}" opens ${s.tab} / ${s.q} / ${s.c}`);
    t.close();
  }
  const t = await openTab("#tab=path&q=m15&c=C");
  const filled = await t.run(`const out={};for(const [tab,sel] of [["trace","#detail .item"],["space","#spacebox circle"],["graph","#graphbox .gn"],["timeline","#tl .ev"]]){$('nav [data-tab="'+tab+'"]').click();out[tab]=document.querySelectorAll(sel).length;if($("#qsel").value!=="m15"||$("#csel").value!=="C")out[tab]=0}return out`);
  note(Object.values(filled).every(Boolean), `old tabs draw and keep m15 / C: ${JSON.stringify(filled)}`);
  await t.run(`$('nav [data-tab="trace"]').click();$('#vgrid button[data-q="m07"][data-c="B"]').click();$('nav [data-tab="path"]').click()`);
  const s = await t.run(state);
  note(s.q === "m07" && s.c === "B", `a choice in the trace grid carries over to the path view: ${s.hash}`);
  await t.run(`location.hash="#tab=graph&q=m15&c=C";await new Promise(r=>setTimeout(r,50))`);
  const g = await t.run(state);
  note(g.tab === "graph" && g.q === "m15" && g.c === "C", "a link pasted into the open page is followed");
  const many = await t.run(`const a=document.querySelectorAll("#graphbox .gn").length;$("#graphbox [data-all]").click();const b=document.querySelectorAll("#graphbox .gn").length;return [a,b,$("#graphbox .counts").textContent]`);
  note(many[0] < many[1], `show everything: ${many[0]} -> ${many[1]} nodes (${many[2]})`);
  note(!t.errors.length, `no JavaScript errors ${t.errors.join("; ")}`);
  t.close();
}

async function checkKeyboard() {
  const t = await openTab("#tab=path&q=m15&c=C");
  const tabTo = async (test, limit = 80) => { for (let i = 0; i < limit; i++) { await t.key("Tab", 9); if (await t.run(`const e=document.activeElement;return ${test}`)) return true; } return false; };
  note(await tabTo(`e.closest("#strip")&&e.dataset.c==="B"`), "Tab reaches the condition strip");
  await t.key("Enter", 13, "\r");
  note(await t.run(`return cur.c==="B"&&document.activeElement.dataset.c==="B"`), "Enter picks condition B and keeps focus");
  note(await tabTo(`e.dataset.n&&e.closest('[data-lane="graph"]')`), "Tab reaches a graph box");
  await t.key("Enter", 13, "\r");
  note(await t.run(`return document.querySelectorAll("#lanes .box.on").length===1&&!!$("#how [data-link]")`), "Enter explains the box and lists its links");
  note(await tabTo(`e.closest("#how")&&e.dataset.link`), "Tab reaches a link in the explanation");
  await t.key("Enter", 13, "\r");
  note(await t.run(`return document.querySelectorAll("#lanes .ln.on").length===1&&/→/.test($("#how h4").textContent)`), "Enter explains the link");
  note(await tabTo(`e.closest("#pgB .gn")`), "Tab reaches a node of the GraphRAG graph");
  await t.key("Enter", 13, "\r");
  note(await t.run(`return $("#pgB .how h4")!==null`), "Enter explains the node");
  note(!t.errors.length, `no JavaScript errors ${t.errors.join("; ")}`);
  t.close();
}

async function checkWidths() {
  for (const width of [1200, 760]) {
    const t = await openTab("#tab=path&q=m15&c=C", width);
    const wide = await t.run(`const out=[];for(const tab of TABS)for(const c of ["A+","B","C-nochunk"]){cur.c=c;$('nav [data-tab="'+tab+'"]').click();if(document.documentElement.scrollWidth>innerWidth)out.push(tab+" "+c+" "+document.documentElement.scrollWidth);
      for(const b of document.querySelectorAll("#lanes .box"))if(b.scrollWidth>b.clientWidth+1)out.push("box text cut "+b.textContent)}return out`);
    note(!wide.length, `${width} px: no sideways scrolling, no cut text ${wide.join("; ")}`);
    t.close();
  }
}

// A real mouse click on boxes, nodes and lines must bring the explanation into view: its heading and
// the start of its first sentence, without scrolling, and not covered by anything else.
async function checkExplanationInView(width, height) {
  let n = 0;
  const bad = [];
  await Promise.all([["m07", "A+"], ["m07", "B"], ["m07", "C"], ["m15", "A+"], ["m15", "B"], ["m15", "C"], ["m36", "A+"], ["m36", "B"], ["m36", "C"]].map(async ([q, c]) => {
    const t = await openTab(`#tab=path&q=${q}&c=${encodeURIComponent(c)}`, width, height);
    const groups = [["#lanes .box", "#how"], ["#lanes .hit", "#how"]];
    for (const g of c === "A+" ? ["#pgB", "#pgC", "#pgdoc"] : ["#pgB", "#pgC"]) groups.push([`${g} .gn`, `${g} .how`], [`${g} .gh`, `${g} .how`]);
    for (const [targets, panel] of groups) {
      const count = await t.run(`return document.querySelectorAll(${JSON.stringify(targets)}).length`);
      // first, last and evenly spread ones in between
      for (const i of new Set([0, 1, 2, 3, 4, 5].map(k => Math.round(k * (count - 1) / 5)))) {
        const at = await t.run(`const e=document.querySelectorAll(${JSON.stringify(targets)})[${i}];e.scrollIntoView({block:"center"});
          const r=e.getBoundingClientRect(),pts=[];
          if(e.getTotalLength){const m=e.getScreenCTM(),len=e.getTotalLength();for(let k=1;k<40;k++){const p=e.getPointAtLength(len*k/40);pts.push([p.x*m.a+m.e,p.y*m.d+m.f])}}
          else pts.push([r.x+r.width/2,r.y+r.height/2]);
          return pts.find(([x,y])=>document.elementFromPoint(x,y)?.closest(${JSON.stringify(targets)})===e)||null`);
        if (!at) continue;  // wholly under other lines: a reader cannot click it either
        await t.click(...at);
        n++;
        const why = await t.run(`const p=document.querySelector(${JSON.stringify(panel)}),h=p.querySelector("h4"),s=p.querySelector("p"),out=[];
          if(!h)return "no explanation";
          const range=document.createRange(),text=s.firstChild,end=text.data.search(/[.:] |[.:]$/);range.setStart(text,0);range.setEnd(text,end<0?text.length:end+1);
          for(const [name,r] of [["heading",h.getBoundingClientRect()],["first sentence",range.getBoundingClientRect()]]){
            if(r.top<0||r.bottom>innerHeight)out.push(name+" outside the window: "+Math.round(r.top)+" to "+Math.round(r.bottom));
            else if(!p.contains(document.elementFromPoint(r.left+4,r.top+4))||!p.contains(document.elementFromPoint(r.left+4,r.bottom-4)))out.push(name+" covered")}
          return out.join(", ")`);
        if (why) bad.push(`${q} ${c} ${targets} ${i}: ${why}`);
      }
    }
    if (t.errors.length) bad.push(...t.errors);
    t.close();
  }));
  note(n > 300 && !bad.length, `${width} x ${height}: explanation in view after ${n} clicks, ${bad.length} problems ${bad.slice(0, 6).join("; ")}`);
}

// What a reader sees after selecting the gold chunk named in the file name.
async function takeGoldScreenshots() {
  const todo = [["m07", "B"], ["m15", "A+"], ["m36", "C"], ["m34", "C-free"], ["m20", "B"], ["m39", "C"], ["m07", "B", 760]];
  await Promise.all(todo.map(async ([q, c, width]) => {
    const t = await openTab(`#tab=path&q=${q}&c=${encodeURIComponent(c)}`, width);
    const chunk = await t.run(`const g=[...document.querySelectorAll('#lanes [data-lane="chunk"] .box.gold')],b=g.find(e=>/not kept|not sent|failed|source only/.test(e.textContent))||g[0];
      b.scrollIntoView({block:"center"});b.click();return b.dataset.n.slice(2)`);
    await t.shot(`gold-${q}-${c.replace("+", "plus")}-${chunk.replace("#", "-")}${width ? `-${width}px` : ""}`, "window");
    t.close();
  }));
}

async function takeScreenshots() {
  const todo = [["m15-path-Aplus", "path", "m15", "A+"], ["m15-path-B", "path", "m15", "B"], ["m15-path-C", "path", "m15", "C"], ["m07-graph-A", "graph", "m07", "A"], ["m07-graph-B", "graph", "m07", "B"],
    ["m07-graph-C", "graph", "m07", "C"], ["m15-vector-space", "space", "m15", "A+"], ["m15-path-C-760px", "path", "m15", "C", 760], ["m36-path-C", "path", "m36", "C"], ["m15-trace-C", "trace", "m15", "C"], ["m01-timeline", "timeline", "m01", "C"]];
  await Promise.all(todo.map(async ([name, tab, q, c, width]) => {
    const t = await openTab(`#tab=${tab}&q=${q}&c=${encodeURIComponent(c)}`, width);
    await t.shot(name);
    if (name === "m15-path-C" || name === "m36-path-C") await t.shot(`${q}-two-graphs`, "#twographs");
    if (name === "m07-graph-C") { await t.run(`$("#graphbox [data-all]").click()`); await t.shot("m07-graph-C-everything"); }
    if (name === "m15-path-C") { await t.run(`$("#path [data-all]").click()`); await t.shot("m15-path-C-everything"); }
    t.close();
  }));
}

try {
  const PARTS = 5;
  const [pairs] = await Promise.all([Promise.all([...Array(PARTS).keys()].map(i => checkPairs(i, PARTS))), checkTabsAndLinks(), checkKeyboard(), checkWidths(),
    checkExplanationInView(1200, 900), checkExplanationInView(760, 900)]);
  const sum = pairs.reduce((s, p) => s + p.n, 0), bad = pairs.flatMap(p => p.bad), errors = pairs.flatMap(p => p.errors);
  note(sum === 560 && !bad.length, `${sum} pairs drawn, ${bad.length} problems ${bad.slice(0, 8).join("; ")}`);
  note(!errors.length, `JavaScript errors over all pairs: ${errors.length} ${errors.slice(0, 3).join("; ")}`);
  const outside = pairs.flatMap(p => p.requests).filter(u => !u.startsWith("file:") && !u.startsWith("about:"));
  note(!outside.length, `network requests: ${outside.length}`);
  if (shots) await Promise.all([takeScreenshots(), takeGoldScreenshots()]);
} finally {
  chrome.removeAllListeners("exit");
  await new Promise(r => { chrome.on("exit", r); chrome.kill(); });
  rmSync(profile, { recursive: true, force: true, maxRetries: 5 });
}
console.log(failures.length ? `${failures.length} checks failed` : "all browser checks passed");
process.exitCode = failures.length ? 1 : 0;
