"""Figures 3-6 (docs/*.svg), results/report.html (the README as an academic report) and
results/explorer.html (path view, trace browser, vector space, knowledge graphs, timeline). The
explorer's model and view code is in scripts/explorer_{model.js,view.js,view.css} and is inlined.

Standard library only. Inputs: README.md, RESEARCH_LOG.md, experiment.json, data/*, work/retrieval/*,
work/kg/*.{csv,provenance.json}, work/explorer/space.json (scripts/export_vectors.py), results/{raw.jsonl,
summary.json, diagnostics.json, traces.jsonl}.

Usage: python3 scripts/make_report.py
"""
import csv
import gzip
import html
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import diagnose  # scripts/ is on sys.path when run as python3 scripts/make_report.py

STUDY = Path(__file__).resolve().parent.parent
DOCS, RES = STUDY / "docs", STUDY / "results"
csv.field_size_limit(sys.maxsize)

# Palette (dataviz reference instance, light surface): categorical slots 1-3, text inks, gridline,
# sequential blue ramp, status colours (always shown with a symbol and a label).
S1, S2, S3 = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID, SURF = "#191919", "#666666", "#e7e7e7", "#ffffff"
BLUES = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced", "#257de0",
         "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]
GOOD, WARN, CRIT = "#0aac23", "#fbb315", "#dc3c3d"
FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
CHUNK_IN_LINE = re.compile(r"Chunk_(\d+): '")
CHUNK_ID_RE = re.compile(r"^d\d{3}#\d+$")
esc = html.escape


def load(p):
    p = Path(p)
    gz = p.with_name(p.name + ".gz")  # the published trace is gzipped (over GitHub's 100 MB file limit)
    text = p.read_text(encoding="utf-8") if p.exists() else gzip.decompress(gz.read_bytes()).decode("utf-8")
    return [json.loads(x) for x in text.splitlines() if x.strip()]


EXP = json.loads((STUDY / "experiment.json").read_text(encoding="utf-8"))
CONDS = [c["id"] for c in EXP["conditions"]]
TYPES = ["inference", "comparison", "temporal", "null"]
SUMMARY = json.loads((RES / "summary.json").read_text(encoding="utf-8"))
DIAG = json.loads((RES / "diagnostics.json").read_text(encoding="utf-8"))
QS = {q["id"]: q for q in load(STUDY / "data/dataset.jsonl")}
CHUNKS = load(STUDY / "data/chunks.jsonl")
CHUNK_IDS = [c["chunk_id"] for c in CHUNKS]
ARTS = {a["doc_id"]: a for a in load(STUDY / "data/articles.jsonl")}
RAW = {(r["condition"], r["qid"]): r for r in load(RES / "raw.jsonl")}
RET = {c: {r["qid"]: r for r in load(STUDY / f"work/retrieval/{c}.jsonl")} for c in CONDS}


def used_items(c, qid):
    return diagnose.used_items(RAW[(c, qid)], RET[c][qid])


# ----------------------------------------------------------------------------------- figures

def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{esc(title)}" font-family="{FONT}">'
            f'<title>{esc(title)}</title><rect width="{w}" height="{h}" fill="{SURF}"/>{body}</svg>\n')


def text(x, y, s, size=12, fill=INK, anchor="start", weight="normal"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{esc(str(s))}</text>')


def hbar(x, y, w, h, fill, tip):
    """Horizontal bar anchored at x with a rounded data end (4px)."""
    if w <= 0:
        return ""
    r = min(4, w / 2, h / 2)
    d = (f"M{x:.1f},{y:.1f} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r:.1f} "
         f"a{r},{r} 0 0 1 {-r},{r} h{-(w - r):.1f} z")
    return f'<path d="{d}" fill="{fill}"><title>{esc(tip)}</title></path>'


def x_axis(x0, x1, y_top, y_bot, ticks=(0, 0.25, 0.5, 0.75, 1.0)):
    out = []
    for t in ticks:
        x = x0 + (x1 - x0) * t
        out.append(f'<line x1="{x:.1f}" y1="{y_top}" x2="{x:.1f}" y2="{y_bot}" stroke="{GRID}" stroke-width="1"/>')
        out.append(text(x, y_bot + 14, f"{t:.2f}".rstrip("0").rstrip(".") if t not in (0, 1) else str(int(t)),
                        11, INK2, "middle"))
    return "".join(out)


def fig_accuracy():
    per, maj = SUMMARY["per_condition"], SUMMARY["majority_baseline"]["overall"]["rate"]
    W, top, row, x0, x1 = 660, 64, 32, 120, 520
    H = top + row * len(CONDS) + 34
    b = [text(x0, 18, "Strict answer accuracy (n = 80 per condition, 95% Wilson CI)", 13, INK, weight="600")]
    b.append(x_axis(x0, x1, top - 10, H - 30))
    bx = x0 + (x1 - x0) * maj
    b.append(f'<line x1="{bx:.1f}" y1="{top - 14}" x2="{bx:.1f}" y2="{H - 30}" stroke="{INK2}" '
             f'stroke-width="1.5" stroke-dasharray="4 3"/>')
    b.append(text(bx, top - 18, f"majority answer {maj:.2f}", 11, INK2, "middle"))
    for i, c in enumerate(CONDS):
        s = per[c]["strict"]
        y = top + row * i + row / 2
        lo, hi = s["ci"]
        tip = f"{c}: {s['rate']:.2f} [{lo:.2f}, {hi:.2f}], {s['k']}/{s['n']} correct"
        b.append(text(x0 - 12, y + 4, c, 12, INK, "end"))
        b.append(f'<g><title>{esc(tip)}</title>'
                 f'<line x1="{x0 + (x1 - x0) * lo:.1f}" y1="{y}" x2="{x0 + (x1 - x0) * hi:.1f}" y2="{y}" '
                 f'stroke="{S1}" stroke-width="2" stroke-linecap="round"/>'
                 f'<circle cx="{x0 + (x1 - x0) * s["rate"]:.1f}" cy="{y}" r="6" fill="{S1}" stroke="{SURF}" stroke-width="2"/>'
                 f'<rect x="{x0}" y="{y - row / 2}" width="{x1 - x0}" height="{row}" fill="transparent"/></g>')
        b.append(text(x1 + 14, y + 4, f"{s['rate']:.2f} [{lo:.2f}, {hi:.2f}]", 11, INK2))
    return svg(W, H, "".join(b), "Figure 3: strict answer accuracy by condition")


def fig_retrieval():
    per = SUMMARY["per_condition"]
    panels = [("Evidence recall in context", lambda p: p["evidence_recall"]),
              ("All facts in context", lambda p: p["evidence_complete"]["rate"]),
              ("MRR@10", lambda p: p["mrr@10"])]
    lw, pw, gap, top, row = 86, 170, 24, 52, 26
    W = lw + len(panels) * (pw + gap)
    H = top + row * len(CONDS) + 30
    b = [text(8, 18, "Retrieval on the 60 answerable questions", 13, INK, weight="600")]
    for i, c in enumerate(CONDS):
        b.append(text(lw - 10, top + row * i + row / 2 + 4, c, 12, INK, "end"))
    for k, (name, f) in enumerate(panels):
        x0 = lw + k * (pw + gap)
        x1 = x0 + pw - 34
        b.append(text(x0, top - 14, name, 12, INK2))
        b.append(x_axis(x0, x1, top - 6, H - 26, ticks=(0, 0.5, 1.0)))
        for i, c in enumerate(CONDS):
            v = f(per[c])
            y = top + row * i + 6
            b.append(hbar(x0, y, (x1 - x0) * v, row - 12, S1, f"{c} - {name}: {v:.2f}"))
            b.append(text(x0 + (x1 - x0) * v + 5, y + row - 15, f"{v:.2f}", 11, INK2))
    return svg(W, H, "".join(b), "Figure 4: retrieval metrics by condition")


def blue_for(v):
    i = min(len(BLUES) - 1, max(0, round(v * (len(BLUES) - 1))))
    return BLUES[i], ("#ffffff" if i >= 7 else INK)


def fig_types():
    per, maj = SUMMARY["per_condition"], SUMMARY["majority_baseline"]["by_type"]
    lw, cw, ch, top = 130, 104, 30, 52
    rows = [(c, {t: per[c]["strict_by_type"][t]["rate"] for t in TYPES}) for c in CONDS]
    rows.append(("majority answer", {t: maj[t]["k"] / maj[t]["n"] for t in TYPES}))
    W, H = lw + cw * 4 + 10, top + ch * len(rows) + 40
    b = [text(8, 18, "Strict accuracy by question type (20 questions per cell)", 13, INK, weight="600")]
    for j, t in enumerate(TYPES):
        b.append(text(lw + cw * j + cw / 2, top - 10, t, 12, INK2, "middle"))
    for i, (name, vals) in enumerate(rows):
        y = top + ch * i + (8 if name == "majority answer" else 0)
        b.append(text(lw - 10, y + ch / 2 + 4, name, 12, INK2 if name == "majority answer" else INK, "end"))
        for j, t in enumerate(TYPES):
            fill, ink = blue_for(vals[t])
            x = lw + cw * j
            b.append(f'<rect x="{x + 1}" y="{y + 1}" width="{cw - 2}" height="{ch - 2}" rx="3" fill="{fill}">'
                     f'<title>{esc(f"{name}, {t}: {vals[t]:.2f}")}</title></rect>')
            b.append(text(x + cw / 2, y + ch / 2 + 4, f"{vals[t]:.2f}", 12, ink, "middle"))
    b.append(text(lw, H - 10, "Darker = higher accuracy. Null = answered \"Insufficient information\".", 11, INK2))
    return svg(W, H, "".join(b), "Figure 5: strict accuracy by question type")


def composition():
    """Share of context characters per kind, over the answerable questions."""
    out = {}
    for c in ["A+", "B", "C", "C-free", "C+meta", "C-nochunk"]:
        tot = defaultdict(int)
        for q in QS.values():
            if q["type"] == "null":
                continue
            seen = set()
            for it in used_items(c, q["id"]):
                n = len(it["text"])
                m = CHUNK_IN_LINE.search(it["text"])
                cid = CHUNK_IDS[int(m.group(1))] if m else (it["id"] if CHUNK_ID_RE.match(it["id"]) else None)
                if cid is None:
                    tot["graph"] += n
                elif cid in seen:
                    tot["repeat"] += n
                else:
                    seen.add(cid)
                    tot["first"] += n
        s = sum(tot.values())
        out[c] = {k: tot[k] / s for k in ("first", "repeat", "graph")}
    return out


def fig_context(comp):
    keys = [("first", "source text, first time", S1), ("repeat", "source text, repeated", S2),
            ("graph", "graph items (entities, relations, reports, metadata)", S3)]
    lw, x0, x1, top, row = 90, 90, 600, 64, 30
    W, H = 640, top + row * len(comp) + 20
    b = [text(8, 18, "Where the 3,000-token context went (share of characters, answerable questions)", 13, INK, weight="600")]
    lx = 8
    for _, name, col in keys:
        b.append(f'<rect x="{lx}" y="32" width="12" height="12" rx="2" fill="{col}"/>')
        b.append(text(lx + 17, 42, name, 11, INK2))
        lx += 26 + len(name) * 6.1
    for i, (c, v) in enumerate(comp.items()):
        y = top + row * i + 5
        b.append(text(lw - 10, y + row / 2, c, 12, INK, "end"))
        x = x0
        for k, name, col in keys:
            w = (x1 - x0) * v[k]
            if w > 0.5:
                b.append(f'<rect x="{x:.1f}" y="{y}" width="{max(0, w - 2):.1f}" height="{row - 10}" fill="{col}">'
                         f'<title>{esc(f"{c}: {name} {v[k]:.0%}")}</title></rect>')
                if w > 40:
                    b.append(text(x + w / 2 - 1, y + row / 2 - 1, f"{v[k]:.0%}", 11, "#ffffff" if col == S1 else INK, "middle"))
            x += w
    return svg(W, H, "".join(b), "Figure 6: composition of the context")


def write_figures():
    comp = composition()
    figs = {"fig3_accuracy": fig_accuracy(), "fig4_retrieval": fig_retrieval(), "fig5_types": fig_types(),
            "fig6_context": fig_context(comp)}
    for name, s in figs.items():
        (DOCS / f"{name}.svg").write_text(s, encoding="utf-8")
    return comp


# ------------------------------------------------------------------------- markdown -> html

def inline(s, link_fix):
    s = esc(s, quote=False)
    codes = []
    s = re.sub(r"`([^`]+)`", lambda m: codes.append(m.group(1)) or f"\x00{len(codes) - 1}\x00", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{link_fix(m.group(2))}">{m.group(1)}</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<em>\1</em>", s)
    return re.sub("\x00(\\d+)\x00", lambda m: f"<code>{codes[int(m.group(1))]}</code>", s)


def md_to_html(md, link_fix, figure):
    lines, out, i = md.split("\n"), [], 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append("<pre><code>" + esc("\n".join(lines[i + 1:j])) + "</code></pre>")
            i = j + 1
            continue
        m = re.match(r"^(#{1,4}) (.*)", ln)
        if m:
            lvl = len(m.group(1))
            out.append(f'<h{lvl} id="{re.sub(r"[^a-z0-9]+", "-", m.group(2).lower()).strip("-")}">'
                       f'{inline(m.group(2), link_fix)}</h{lvl}>')
            i += 1
            continue
        m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$", ln)
        if m:
            cap = ""
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines) and lines[j].startswith("*Figure"):
                k = j
                buf = []
                while k < len(lines) and lines[k].strip():
                    buf.append(lines[k])
                    k += 1
                cap = " ".join(buf).strip().strip("*")
                i = k
            else:
                i += 1
            out.append(figure(m.group(2), m.group(1), inline(cap, link_fix)))
            continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[2:]]
            t = ["<table><thead><tr>" + "".join(f"<th>{inline(c, link_fix)}</th>" for c in head) + "</tr></thead><tbody>"]
            t += ["<tr>" + "".join(f"<td>{inline(c, link_fix)}</td>" for c in r) + "</tr>" for r in body]
            out.append("".join(t) + "</tbody></table>")
            continue
        if re.match(r"^\s*(- |\d+\. )", ln):
            items, ordered = [], bool(re.match(r"^\s*\d+\. ", ln))
            while i < len(lines) and lines[i].strip():
                mm = re.match(r"^(\s*)(- |\d+\. )(.*)", lines[i])
                if mm:
                    items.append([len(mm.group(1)), mm.group(3)])
                else:
                    items[-1][1] += " " + lines[i].strip()
                i += 1
            html_items, depth = [], 0
            tag = "ol" if ordered else "ul"
            html_items.append(f"<{tag}>")
            for ind, txt in items:
                d = ind // 2
                while d > depth:
                    html_items.append("<ul>")
                    depth += 1
                while d < depth:
                    html_items.append("</ul>")
                    depth -= 1
                html_items.append(f"<li>{inline(txt, link_fix)}</li>")
            html_items.append("</ul>" * depth + f"</{tag}>")
            out.append("".join(html_items))
            continue
        if ln.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(lines[i].lstrip("> ").strip())
                i += 1
            out.append(f'<div class="note">{inline(" ".join(buf), link_fix)}</div>')
            continue
        if not ln.strip():
            i += 1
            continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||```|!\[|\s*- |\s*\d+\. |>)", lines[i]):
            buf.append(lines[i].strip())
            i += 1
        if buf:
            out.append(f"<p>{inline(' '.join(buf), link_fix)}</p>")
        else:
            i += 1
    return "\n".join(out)


def readme_sections():
    md = (STUDY / "README.md").read_text(encoding="utf-8")
    title = re.search(r"^# (.*)$", md, re.M).group(1)
    found = re.search(r"## Abstract\n(.*?)\n(?=## )", md, re.S)
    abstract, body = found.group(1).strip(), md[found.end():]
    body = re.sub(r"## 7\. How to reproduce.*?(?=\n## 8\.)", "", body, flags=re.S)  # README only
    return title, abstract, body


def correction_box(body_html):
    """The correction in the README's Status paragraph, with "section N" linked; empty when there is none."""
    md = (STUDY / "README.md").read_text(encoding="utf-8")
    status = re.search(r"^\*\*Status:\*\*.*?(?=\n\s*\n)", md, re.M | re.S)
    found = status and re.search(r"\*\*Corrected .*", status.group(0), re.S)
    if not found:
        return ""

    def link(m):
        return f'<a href="#{re.search(rf"""<h2 id="({m.group(1)}-[^"]*)">""", body_html).group(1)}">{m.group(0)}</a>'
    text = inline(" ".join(found.group(0).split()), report_link)
    return f'<div class="disclaimer">{re.sub(r"section (\d+)", link, text)}</div>\n'


def report_link(u):
    if re.match(r"^(https?:|#|mailto:)", u):
        return u
    if u.startswith("results/"):
        return u[len("results/"):]
    return "../" + u


REPORT_CSS = """
:root{--ink:#191919;--ink2:#555;--rule:#d9d9d9;--accent:#257de0}
body{margin:0;background:#fafafa;color:var(--ink);font:17px/1.6 Georgia,'Times New Roman',serif}
main{max-width:860px;margin:0 auto;padding:48px 40px 80px;background:#fff;box-shadow:0 0 0 1px #eee}
h1{font-size:30px;line-height:1.25;margin:0 0 10px} h2{font-size:22px;margin:42px 0 10px;border-bottom:1px solid var(--rule);padding-bottom:4px}
h3{font-size:18px;margin:28px 0 8px} h4{font-size:16px}
.meta{color:var(--ink2);font:14px/1.5 system-ui,sans-serif;margin-bottom:18px}
.disclaimer{font:14px/1.5 system-ui,sans-serif;background:#fff8e6;border-left:4px solid #f2a600;padding:10px 14px;margin:18px 0}
.abstract{background:#f4f7fb;border-left:4px solid var(--accent);padding:14px 20px;margin:22px 0}
.abstract h2{border:0;margin:0 0 6px;font-size:16px;text-transform:uppercase;letter-spacing:.06em}
.note{font:15px/1.5 system-ui,sans-serif;color:var(--ink2);border-left:3px solid var(--rule);padding-left:12px}
p,li{text-align:left} table{border-collapse:collapse;margin:14px 0;font:13.5px/1.4 system-ui,sans-serif;width:100%}
thead th{border-top:2px solid var(--ink);border-bottom:1px solid var(--ink);text-align:left;padding:5px 7px;vertical-align:bottom}
tbody td{padding:4px 7px;border-bottom:1px solid #eee;vertical-align:top} tbody tr:last-child td{border-bottom:2px solid var(--ink)}
code{font:13px ui-monospace,Menlo,Consolas,monospace;background:#f2f2f2;padding:1px 4px;border-radius:3px}
pre{background:#f6f6f6;padding:12px;overflow:auto;font-size:12.5px}
figure{margin:22px 0;text-align:center} figure svg,figure img{max-width:100%;height:auto}
figcaption{font:14px/1.45 system-ui,sans-serif;color:var(--ink2);text-align:left;margin-top:6px}
a{color:#1b64be} nav.toc{font:14px/1.6 system-ui,sans-serif;columns:2;margin:10px 0 20px}
nav.toc a{text-decoration:none} .links{font:14px system-ui,sans-serif}
"""


def build_report():
    title, abstract, body = readme_sections()

    def figure(src, alt, cap):
        p = (STUDY / src).resolve()
        content = p.read_text(encoding="utf-8") if p.suffix == ".svg" else f'<img src="{report_link(src)}" alt="{esc(alt)}">'
        content = re.sub(r"<\?xml[^>]*\?>", "", content)
        # inlined SVGs share one id namespace: prefix ids so each figure keeps its own markers
        content = re.sub(r'(id="|url\(#)', rf"\g<1>{p.stem}-", content)
        return f"<figure>{content}<figcaption>{cap}</figcaption></figure>"

    body_html = md_to_html(body, report_link, figure)
    toc = "".join(f'<a href="#{m.group(1)}">{m.group(2)}</a><br>'
                  for m in re.finditer(r'<h2 id="([^"]+)">(.*?)</h2>', body_html))
    versions = ("Generator and extractor Qwen4-35B-A3B; embedding bge-m3; reranker BGE-Reranker-V2-M3; "
                "Qdrant 1.20.4; graphrag 3.3.0; KGs_for_Vertical_AI @ a1d324d; LiteLLM 1.114.2")
    author = EXP.get("author", "")
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title>
<style>{REPORT_CSS}</style></head><body><main>
<h1>{esc(title)}</h1>
<div class="meta">{esc(author)} · main study 2026-12-19, follow-up 2026-12-26 · report generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC<br>{esc(versions)}</div>
{correction_box(body_html)}<div class="disclaimer">This is a personal experiment. It is not a service and not a validated evaluation product.
Results apply only to the setup described here: 150 news articles, 80 questions in the main study and 160 new ones in a
follow-up experiment, each answered once per method.</div>
<p class="links">Interactive companion: <a href="explorer.html">explorer.html</a>: the path from each question
to its answer in every condition, the GraphRAG graph and the ontology graph side by side, the vector space,
a trace browser for every question × condition, and the timeline of the runs.</p>
<div class="abstract"><h2>Abstract</h2>{md_to_html(abstract, report_link, figure)}</div>
<nav class="toc">{toc}</nav>
{body_html}
</main></body></html>"""
    (RES / "report.html").write_text(doc, encoding="utf-8")
    return len(doc)


# ---------------------------------------------------------------------------------- explorer

def read_graph(path):
    """row position -> (attr, type) from the authors' CSV (nodes block, blank line, edges block).
    Subgraph edges index nodes by row position (as attrs[u] in run_c.retrieve), not by node_id."""
    nodes = {}
    with open(path, newline="", encoding="utf-8") as f:
        rd = csv.reader(f)
        next(rd)
        for row in rd:
            if not row:
                break
            nodes[len(nodes)] = (row[1], row[2])
    return nodes


class RecordedGraph:
    """One C variant's graph with the chunks each node and relation was extracted from.

    C-nochunk and C + meta reuse C's extraction, so C's provenance is read for them too: the C + meta
    file mixes in the metadata nodes, which can share a name with an extracted entity ("The Verge")."""

    def __init__(self, variant):
        self.nodes = read_graph(STUDY / f"work/kg/{variant}.csv")
        source = "C-free" if variant == "C-free" else "C"
        self.prov = json.loads((STUDY / f"work/kg/{source}.provenance.json").read_text(encoding="utf-8"))
        # build_meta appends its Article/Outlet/Date/Category nodes after C's nodes
        self.first_meta = len(read_graph(STUDY / "work/kg/C.csv")) if variant == "C+meta" else len(self.nodes)
        self.table = {}  # node -> [text, type, source chunk indices, chunk index of a chunk node, is metadata]

        # a double quotation mark inside a name breaks the builder's CSV quoting, so such a name reads back
        # changed; it is found by comparing without quotation marks and shown as provenance spells it
        self.spelling = {self.unquoted(name): name for name in self.prov["nodes"] if '"' in name}

    @staticmethod
    def unquoted(name):
        return name.replace('"', "").replace("'", "")

    def name(self, n):
        attr = self.nodes[n][0]
        return attr if n >= self.first_meta or attr in self.prov["nodes"] else self.spelling.get(self.unquoted(attr), attr)

    def chunk_of(self, n):
        m = re.match(r"Chunk_(\d+):", self.nodes[n][0])
        return int(m.group(1)) if m else None

    def meta_chunks(self, n):
        attr, kind = self.nodes[n]
        field = {"Article": lambda a: "Article: " + a["title"].replace('"', "'"), "Outlet": lambda a: a["source"],
                 "Date": lambda a: a["published_at"][:10], "Category": lambda a: a["category"]}[kind]
        docs = {d for d, a in ARTS.items() if field(a) == attr}
        return [i for i, c in enumerate(CHUNK_IDS) if c.split("#")[0] in docs]

    def add(self, n):
        if n not in self.table:
            attr, kind = self.name(n), self.nodes[n][1]
            chunk, meta = self.chunk_of(n), n >= self.first_meta
            src = [chunk] if chunk is not None else self.meta_chunks(n) if meta else self.prov["nodes"].get(attr, [])
            self.table[n] = [None if chunk is not None else attr, kind, src, chunk, int(meta)]

    def edge_sources(self, u, rel, v):
        for n in (u, v):  # CONTAINS_ENTITY and hasChunk: the chunk node itself
            if self.chunk_of(n) is not None:
                return [self.chunk_of(n)]
        if u >= self.first_meta:
            return self.meta_chunks(u)
        return self.prov["rels"].get(f"{self.name(u)}\t{rel}\t{self.name(v)}", [])

    def subgraph(self, sub):
        sim = {n["attr"]: n["sim"] for n in sub["nodes"]}  # the record keeps the first 200 characters
        ids = sorted({n for u, _, v in sub["edges"] for n in (u, v)})
        for n in ids:
            self.add(n)
        return {"n": [[n, sim[self.nodes[n][0][:200]]] for n in ids],
                "e": [[u, rel, v, self.edge_sources(u, rel, v)] for u, rel, v in sub["edges"]]}


def failed_chunks():
    """Chunks whose extraction failed, per C variant; C-nochunk and C + meta reuse C's extraction."""
    failed = {v: [f["chunk"] for f in json.loads((STUDY / f"work/kg/{v}.stats.json").read_text(encoding="utf-8"))["failed_chunks"]]
              for v in ("C", "C-free")}
    return {**failed, "C-nochunk": failed["C"], "C+meta": failed["C"]}


def vector_ranking(c, qid, used, gold):
    """[chunk, rank, similarity, similarity rank, rerank score or None, sent] for the top 20, plus every
    chunk that was sent and every gold chunk, wherever they rank."""
    cos = RET["A"][qid]  # A+ reranks A's search result
    cos_rank = {cid: i for i, cid in enumerate(cos["ranked_chunks"], 1)}
    rerank = RET["A+"][qid]["scores"] if c == "A+" else {}
    return [[cid, i, cos["scores"][cid], cos_rank[cid], rerank.get(cid), int(cid in used)]
            for i, cid in enumerate(RET[c][qid]["ranked_chunks"], 1) if i <= 20 or cid in used or cid in gold]


def gateway_calls():
    calls = {}
    for t in load(RES / "traces.jsonl"):
        if not t.get("qid") or not t.get("condition") or t.get("phase") != "query":
            continue
        key = (t["condition"], t["qid"], t.get("step"))
        if key not in calls or t["ts"] > calls[key]["ts"]:
            calls[key] = {"ts": t["ts"], "alias": t["model_alias"], "step": t.get("step"), "ok": t["ok"],
                          "latency_s": round(t.get("latency_s") or 0, 3), "prompt": t.get("prompt_tokens"),
                          "completion": t.get("completion_tokens"), "reasoning": t.get("reasoning_tokens")}
    out = defaultdict(list)
    for (c, q, _), v in calls.items():
        out[(c, q)].append(v)
    return {k: sorted(v, key=lambda x: x["ts"]) for k, v in out.items()}


def timeline():
    log = (STUDY / "RESEARCH_LOG.md").read_text(encoding="utf-8")

    def cells(line):
        # split a markdown table row on "|" outside backticks (cells quote `[outlet | date | ...]`)
        out, buf, code = [], "", False
        for ch in line.strip().strip("|"):
            if ch == "`":
                code = not code
            if ch == "|" and not code:
                out.append(buf.strip())
                buf = ""
            else:
                buf += ch
        return out + [buf.strip()]

    def table(section):
        m = re.search(rf"## {section}.*?\n\n(\|.*?)(?:\n\n|\Z)", log, re.S)
        return [cells(ln) for ln in m.group(1).splitlines()][2:]

    def when(s):
        m = re.search(r"(\d{4}-\d{2}-\d{2})(?:\s+~?(\d{2}):?([0-9x]{0,2}))?", s)
        if not m:
            return None
        hh, mm = m.group(2) or "00", (m.group(3) or "00").replace("x", "0").ljust(2, "0")
        return f"{m.group(1)}T{hh}:{mm}"

    ev = []
    runs = [(when(r[0]), r) for r in table("Runs")]
    first = min(w for w, _ in runs if w)
    last = max(w for w, _ in runs if w and w[:10] == first[:10])  # the study ran in one day; later rows are page work
    for w, r in runs:
        ev.append({"t": w or first, "kind": "run", "title": r[1].replace("**", ""), "label": r[0], "text": r[3]})
    for d in table("Deviations from the design"):
        ev.append({"t": last, "kind": "deviation", "title": f"Deviation {d[0]}", "label": "recorded during the run",
                   "text": f"{d[1]} Why: {d[2]} Effect: {d[3]}"})
    m = re.search(r"## Mechanism diagnostics.*?\n\n(.*?)\n## ", log, re.S)
    if m:
        ev.append({"t": last[:13] + ":58", "kind": "analysis", "title": "Mechanism diagnostics", "label": "after the run",
                   "text": " ".join(m.group(1).split())})
    ev.sort(key=lambda e: e["t"])
    for e in ev:
        e["html"] = inline(e.pop("text"), report_link)
    return ev


def explorer_data():
    space = json.loads((STUDY / "work/explorer/space.json").read_text(encoding="utf-8"))
    calls = gateway_calls()
    graphs = {c: RecordedGraph(c) for c in ("C", "C-free", "C-nochunk", "C+meta")}
    chunks = {c["chunk_id"]: {"t": c["text"]} for c in CHUNKS}
    rows = {}
    for (c, qid), r in RAW.items():
        rec = RET[c][qid]
        used = {it["id"] for it in used_items(c, qid)}
        gold = set(QS[qid]["gold_chunks"])
        items, dropped = [], 0
        for it in rec["items"]:
            if it["id"] not in used:
                dropped += 1
                if dropped > 25:  # the explorer lists the first 25 dropped items and states the total
                    continue
            is_chunk = CHUNK_ID_RE.match(it["id"]) and it["id"] in chunks
            t = None if is_chunk else (it["text"] if it["id"] in used else it["text"][:160])
            m = CHUNK_IN_LINE.search(it["text"]) if it["id"] in used else None
            if m and t and len(t) > 400:
                # C lines embed a whole chunk (JSON-escaped): store a reference and the rest of the line
                cid = CHUNK_IDS[int(m.group(1))]
                # C: "(Chunk_n: '...' -- REL -- X)"; C+meta: "(Article -- hasChunk -- Chunk_n: '...')"
                rest = t[m.end():]  # search after the chunk start: an Article title can hold "' -- " too
                tail = rest[rest.rfind("' -- ") + 1:] if "' -- " in rest else rest[rest.rfind("'") + 1:]
                head = t[:m.end() - 1]
                t = {"head": head, "ck": cid, "tail": tail}
            src = it["source_chunks"]
            item = {"id": it["id"], "t": t, "s": src if c == "B" else src[:8], "u": it["id"] in used}
            if m:
                item["ck"] = int(m.group(1))  # the chunk whose text this line carries
            if gold & set(src):
                item["gs"] = 1  # over the full source list, which may be longer than "s"
            items.append(item)
        row = {k: r[k] for k in ("strict", "official", "abstained", "evidence_recall", "evidence_complete",
                                 "facts_reached", "hits@4", "hits@10", "map@10", "mrr@10", "answer",
                                 "citations", "citations_valid", "cited_chunks", "cites_gold",
                                 "context_tokens", "gen_latency_s", "retrieval_steps")}
        u = r["gen_usage"]
        row["gen"] = {"prompt": u.get("prompt_tokens"), "completion": u.get("completion_tokens"),
                      "reasoning": (u.get("completion_tokens_details") or {}).get("reasoning_tokens")}
        row["al"] = r["answer_line"]
        row["ranked"] = rec["ranked_chunks"][:20]
        if c in ("A", "A+"):
            row["vec"] = vector_ranking(c, qid, used, gold)
        row["n_dropped"] = dropped
        # chunks whose text reached the context (not merely linked by provenance)
        row["ctx_chunks"] = sorted({CHUNK_IDS[int(m.group(1))] if (m := CHUNK_IN_LINE.search(it["text"])) else it["id"]
                                    for it in rec["items"] if it["id"] in used
                                    and (CHUNK_IN_LINE.search(it["text"]) or CHUNK_ID_RE.match(it["id"]))})
        row["items"] = items
        row["calls"] = calls.get((c, qid), [])
        if "subgraph" in rec:
            row["graph"] = graphs[c].subgraph(rec["subgraph"])
        rows[f"{c}|{qid}"] = row
    qs = [{"id": q["id"], "type": q["type"], "q": q["question"], "a": q["answer"], "gold": q["gold_chunks"],
           "facts": [{"f": e["fact"], "doc": e["doc_id"]} for e in q["evidence"]]} for q in QS.values()]
    classes = len(re.findall(r"^\S+ a owl:Class", (STUDY / "data/ontology_clean.ttl").read_text(encoding="utf-8"), re.M))
    arts = {d: {"o": a["source"], "d": a["published_at"][:10], "c": a["category"], "t": a["title"]} for d, a in ARTS.items()}
    return {"conds": CONDS, "types": TYPES, "questions": qs, "chunks": chunks, "chunk_ids": CHUNK_IDS, "articles": arts,
            "kg": {c: g.table for c, g in graphs.items()}, "ontology_classes": classes, "failed": failed_chunks(),
            "space": space, "rows": rows, "timeline": timeline(),
            "summary": {c: {"strict": SUMMARY["per_condition"][c]["strict"]["rate"]} for c in CONDS}}


EXPLORER_HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Explorer - cross-document RAG study</title>
<style>
:root{--ink:#191919;--ink2:#666;--grid:#e7e7e7;--s1:#257de0;--s2:#f47230;--s3:#00b894;--good:#0aac23;--warn:#fbb315;--crit:#dc3c3d;--bg:#fff;--panel:#f7f7f8}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:var(--ink);background:var(--bg)}
header{padding:12px 20px;border-bottom:1px solid var(--grid);display:flex;gap:18px;align-items:center;flex-wrap:wrap}
header h1{font-size:17px;margin:0}nav button{border:0;background:none;padding:8px 12px;font:inherit;cursor:pointer;border-bottom:2px solid transparent;color:var(--ink2)}
nav button.on{color:var(--ink);border-color:var(--s1);font-weight:600}
.bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:10px 20px;background:var(--panel);border-bottom:1px solid var(--grid)}
select{font:inherit;padding:4px 6px;max-width:560px}
section{display:none;padding:14px 20px}section.on{display:block}
.cols{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:18px}
.card{border:1px solid var(--grid);border-radius:8px;padding:12px 14px;margin-bottom:12px;background:#fff}
.card h3{margin:0 0 8px;font-size:14px}.muted{color:var(--ink2)}.small{font-size:12px}
.legend span{display:inline-flex;align-items:center;gap:5px;margin-right:14px;font-size:12px;color:var(--ink2)}
.dot{width:10px;height:10px;border-radius:50%;display:inline-block}
#tip{position:fixed;pointer-events:none;background:#fff;border:1px solid #ccc;border-radius:6px;padding:6px 8px;font-size:12px;max-width:360px;box-shadow:0 2px 8px rgba(0,0,0,.12);display:none;z-index:9}
table.grid{border-collapse:separate;border-spacing:2px;font-size:12px}table.grid td,table.grid th{padding:0}
table.grid th{font-weight:600;color:var(--ink2);padding:2px 4px;text-align:center}
.cell{width:30px;height:20px;border-radius:3px;display:flex;align-items:center;justify-content:center;cursor:pointer;font-size:12px;font-weight:700}
.cell.ok{background:#e3f6e6;color:#0b6b1a}.cell.ab{background:#fff4d6;color:#7a5600}.cell.no{background:#fde4e4;color:#a32222}.cell.sel{outline:2px solid var(--ink)}
.qcell{text-align:left!important;color:var(--ink);cursor:pointer;white-space:nowrap}
.step{display:grid;grid-template-columns:150px 1fr 90px 160px;gap:8px;padding:4px 0;border-bottom:1px dashed #eee;font-size:13px}
.item{border-left:3px solid #ddd;padding:4px 8px;margin:4px 0;font-size:12.5px;white-space:pre-wrap;word-break:break-word}
.item.used{border-color:var(--s1)}.item.drop{opacity:.55}.item.gold{background:#fff1e8}
.tag{display:inline-block;font-size:11px;padding:0 5px;border-radius:3px;background:#eee;margin-right:4px}
.tag.gold{background:#fde0cc}.tag.cit{background:#dbe9fb}
.ans{white-space:pre-wrap;background:#f7f9fc;padding:8px;border-radius:6px;font-size:13px}
.verdict span{margin-right:14px}
.tl{position:relative;margin-left:120px;border-left:2px solid var(--grid);padding-left:18px}
.ev{position:relative;margin:0 0 14px}.ev:before{content:"";position:absolute;left:-25px;top:5px;width:10px;height:10px;border-radius:50%;background:var(--s1)}
.ev.deviation:before{background:var(--crit)}.ev.analysis:before{background:var(--s3)}
.ev .when{position:absolute;left:-140px;width:110px;text-align:right;color:var(--ink2);font-size:12px}
.ev .kind{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--ink2)}
svg text{font-family:system-ui,sans-serif}
__STYLE__</style></head><body>
<header><h1>Cross-document RAG: explorer</h1>
<nav aria-label="Views"><button data-tab="path">Path view</button><button data-tab="trace">Trace browser</button><button data-tab="space">Vector space</button><button data-tab="graph">Knowledge graph</button><button data-tab="timeline">Timeline</button></nav>
<a class="small" href="report.html">← report</a>
<span class="small muted">Personal experiment by __AUTHOR__ - not a service or a validated evaluation product; one run, 80 questions, 150 articles.</span></header>
<div class="bar"><label>Question <select id="qsel"></select></label><label>Condition <select id="csel"></select></label>
<span id="qinfo" class="small muted"></span></div>
<section id="path">
<p class="qtext" id="pq"></p>
<div class="strip" id="strip" role="group" aria-label="Conditions"></div>
<div class="card"><div class="cardhead"><h3 id="ptitle"></h3><button class="act" data-all></button></div>
<p class="small muted" id="pcount"></p>
<div class="legend"><span><i class="sw gold"></i>gold evidence</span><span><i class="sw out"></i>retrieved but not sent, or a candidate GraphRAG did not keep</span><span><i class="sw src"></i>source only: linked to a graph item; its text was not sent</span><span>Select any box or line to see how it was made.</span></div>
<div class="path" id="lanes"></div>
<div id="how" class="how" tabindex="-1" aria-live="polite"></div>
<div id="facts"></div></div>
<div class="card" id="twographs"><h3>Two separately built graphs for this question</h3>
<p class="small muted" id="gintro"></p>
<div class="legend">__GRAPH_LEGEND__</div>
<div class="two"><div class="gpanel" id="pgB"></div><div class="gpanel" id="pgC"></div></div></div>
<div class="two" id="plots"><div class="card"><h3>Vector plot</h3>
<div class="legend">__SPACE_LEGEND__</div><div id="pspace"></div><p class="small muted" id="pspacenote"></p></div>
<div class="card gpanel" id="pgdoc"></div></div></section>
<section id="trace"><div class="cols">
<div><div class="card"><h3>All 80 questions × 7 conditions</h3>
<div class="legend"><span><b style="color:#0b6b1a">✓</b> correct (strict)</span><span><b style="color:#7a5600">∅</b> "Insufficient information" on an answerable question</span><span><b style="color:#a32222">✗</b> wrong answer</span></div>
<div style="max-height:70vh;overflow:auto"><table class="grid" id="vgrid"></table></div></div></div>
<div id="detail"></div></div></section>
<section id="space"><div class="card"><h3>Chunk embeddings (bge-m3), first two principal components</h3>
<div class="legend">__SPACE_LEGEND__</div>
<div id="spacebox"></div><p class="small muted" id="spacenote"></p></div></section>
<section id="graph"><div class="card"><div class="legend">__GRAPH_LEGEND__</div>
<div class="gpanel" id="graphbox"></div></div></section>
<section id="timeline"><div class="card"><h3>Runs, deviations and diagnostics (from RESEARCH_LOG.md)</h3><div class="tl" id="tl"></div></div></section>
<div id="tip"></div>
<script id="data">const D=__DATA__;</script>
<script id="model">
__MODEL__</script>
<script id="view">
__VIEW__</script>
<script>
const $=s=>document.querySelector(s),esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const Q=Object.fromEntries(D.questions.map(q=>[q.id,q]));let cur={q:D.questions[0].id,c:"C"},tab="path";
const tip=$("#tip");function showTip(e,h){tip.innerHTML=h;tip.style.display="block";tip.style.left=Math.min(e.clientX+12,innerWidth-370)+"px";tip.style.top=(e.clientY+12)+"px"}function hideTip(){tip.style.display="none"}
const art=cid=>D.articles[cid.split("#")[0]]||{};
D.questions.forEach(q=>$("#qsel").insertAdjacentHTML("beforeend",`<option value="${q.id}">${q.id} [${q.type}] ${esc(q.q.slice(0,90))}…</option>`));
D.conds.forEach(c=>$("#csel").insertAdjacentHTML("beforeend",`<option ${c===cur.c?"selected":""}>${c}</option>`));
$("#qsel").onchange=e=>{cur.q=e.target.value;render()};$("#csel").onchange=e=>{cur.c=e.target.value;render()};
document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>{tab=b.dataset.tab;render()});
function grid(){let h="<tr><th></th>"+D.conds.map(c=>`<th>${c}</th>`).join("")+"</tr>";
 for(const q of D.questions){h+=`<tr><th class="qcell"><button class="plain" data-q="${q.id}">${q.id} <span class="muted">${q.type.slice(0,4)}</span></button></th>`;
  for(const c of D.conds){const r=D.rows[c+"|"+q.id],{key:k,mark:s,word}=verdictOf(r,q);h+=`<td><button class="cell ${k} ${cur.q===q.id&&cur.c===c?"sel":""}" data-q="${q.id}" data-c="${c}" title="${q.id} × ${c}: ${word}" aria-label="${q.id}, ${c}: ${word}">${s}</button></td>`}h+="</tr>"}
 h+="<tr><th class='qcell'>accuracy</th>"+D.conds.map(c=>`<th>${D.summary[c].strict.toFixed(2)}</th>`).join("")+"</tr>";
 $("#vgrid").innerHTML=h;$("#vgrid").onclick=e=>{const t=e.target.closest("[data-q]");if(!t)return;cur.q=t.dataset.q;if(t.dataset.c)cur.c=t.dataset.c;render();$(`#vgrid [data-q="${cur.q}"]${t.dataset.c?`[data-c="${cur.c}"]`:""}`).focus({preventScroll:true})}}
function itemText(it){if(it.t&&typeof it.t==="object")return it.t.head+"'"+(D.chunks[it.t.ck]||{t:""}).t+"'"+it.t.tail;return it.t??(D.chunks[it.id]?D.chunks[it.id].t:"")}
function detail(){const q=Q[cur.q],r=D.rows[cur.c+"|"+cur.q],gold=new Set(q.gold),{mark:s,word:vt}=verdictOf(r,q);
 let h=`<div class="card"><h3>${q.id} · ${q.type} · ${cur.c}</h3><p>${esc(q.q)}</p><p class="small"><b>Gold answer:</b> ${esc(q.a)} · <b>gold chunks:</b> ${q.gold.map(g=>`<span class="tag gold">${g}</span>`).join("")||"none (null question)"}</p>
 ${q.facts.map((f,i)=>`<div class="small" style="margin:2px 0">${r.facts_reached&&r.facts_reached[i]?"<b style='color:#0b6b1a'>✓ in context</b>":"<b style='color:#a32222'>✗ not in context</b>"} <span class="muted">[${f.doc} · ${esc((D.articles[f.doc]||{}).o)}]</span> ${esc(f.f)}</div>`).join("")}</div>`;
 h+=`<div class="card"><h3>1 · Steps (time and tokens)</h3><div class="step muted small"><b>step</b><b>detail</b><b>time</b><b>tokens (prompt / completion / reasoning)</b></div>`;
 for(const st of r.retrieval_steps){const c=r.calls.find(x=>x.step===st.name);h+=`<div class="step"><span>${esc(st.name)}</span><span class="small muted">${esc(JSON.stringify(st.detail||{})).slice(0,220)}</span><span>${(st.duration_s??0).toFixed(2)} s</span><span class="small">${c?`${c.alias}: ${c.prompt??"-"} / ${c.completion??"-"} / ${c.reasoning??"-"}`:""}</span></div>`}
 h+=`<div class="step"><span>generate (gen)</span><span class="small muted">Qwen4-35B-A3B, shared prompt, context ${r.context_tokens} tokens</span><span>${r.gen_latency_s.toFixed(2)} s</span><span class="small">${r.gen.prompt} / ${r.gen.completion} / ${r.gen.reasoning??"-"}</span></div>
 <p class="small muted">Times from the pipeline's own step log; tokens from the LiteLLM gateway trace. ${cur.c==="B"?"GraphRAG's own query embedding calls carry no question tag, so they are not listed.":""}</p></div>`;
 const used=r.items.filter(i=>i.u),drop=r.items.filter(i=>!i.u),cited=new Set(r.citations_valid);
 h+=`<div class="card"><h3>2 · Context sent to the generator (${used.length} items sent, ${r.n_dropped} retrieved but not sent)</h3>${r.n_dropped?`<p class="small muted">${esc(NOT_SENT)}</p>`:cur.c==="B"?'<p class="small muted">Every recorded item was sent. What GraphRAG itself dropped is not in the record.</p>':""}${/^C/.test(cur.c)?'<p class="small muted">C lines embed the chunk text; the generator received it JSON-escaped (\\u2019, \\n), shown here decoded.</p>':""}`;
 for(const it of used){const g=gold.has(it.ck!=null?D.chunk_ids[it.ck]:it.id);h+=`<div class="item used ${g?"gold":""}"><span class="tag">${esc(it.id)}</span>${cited.has(it.id)?'<span class="tag cit">cited</span>':""}${g?'<span class="tag gold">gold chunk</span>':it.gs?'<span class="tag">linked to a gold chunk, without its text</span>':""}<span class="muted small">→ ${it.s.slice(0,4).join(", ")}</span>\n${esc(itemText(it)).slice(0,1600)}</div>`}
 if(drop.length)h+=`<details><summary class="small muted">Items not sent (first ${drop.length} of ${r.n_dropped})</summary>${drop.map(it=>`<div class="item drop"><span class="tag">${esc(it.id)}</span>${esc(itemText(it)).slice(0,240)}</div>`).join("")}</details>`;
 h+=`</div><div class="card"><h3>3 · Answer with citations</h3><div class="ans">${esc(r.answer).replace(/\[([^\]]+)\]/g,(m,x)=>`<b style="color:#1b64be">[${x}]</b>`)}</div>
 <p class="small">Cited chunks: ${r.cited_chunks.map(c=>`<span class="tag ${gold.has(c)?"gold":""}">${c}</span>`).join("")||"none"}</p></div>`;
 h+=`<div class="card verdict"><h3>4 · Verdict</h3><span><b>${s} ${vt}</b> (strict)</span><span>official: ${r.official?"✓":"✗"}</span>${q.type!=="null"?`<span>evidence recall ${r.evidence_recall.toFixed(2)}</span><span>Hits@4 ${r["hits@4"]}</span><span>MRR@10 ${r["mrr@10"].toFixed(2)}</span>`:""}<span>cites gold: ${r.cites_gold?"yes":"no"}</span>
 <p class="small muted">Ranked chunks (first 10): ${r.ranked.slice(0,10).map(c=>`<span class="tag ${gold.has(c)?"gold":""}">${c}</span>`).join("")}</p></div>`;
 $("#detail").innerHTML=h}
function space(box,note){const S=D.space,r=D.rows[cur.c+"|"+cur.q],q=Q[cur.q],gold=new Set(q.gold),used=new Set(r.ctx_chunks);
 const pts=S.chunks.concat(S.questions),xs=pts.map(p=>p.x),ys=pts.map(p=>p.y),W=900,H=560,m=20;
 const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys),X=v=>m+(v-x0)/(x1-x0)*(W-2*m),Y=v=>H-m-(v-y0)/(y1-y0)*(H-2*m);
 let h=`<svg viewBox="0 0 ${W} ${H}" width="100%" style="max-width:${W}px;background:#fff">`;
 const order=S.chunks.slice().sort((a,b)=>(used.has(a.id)+gold.has(a.id))-(used.has(b.id)+gold.has(b.id)));
 for(const p of order){const u=used.has(p.id),g=gold.has(p.id);h+=`<circle cx="${X(p.x).toFixed(1)}" cy="${Y(p.y).toFixed(1)}" r="${u||g?6:3.5}" fill="${u?"#257de0":g?"#fff":"#c9c9c9"}" stroke="${g?"#f47230":"#fff"}" stroke-width="${g?2.5:1}" data-c="${p.id}"${u||g?` tabindex="0" role="img" aria-label="${p.id}, ${esc(art(p.id).o)}${g?", gold evidence":""}${u?", in the context":", not in the context"}"`:""}/>`}
 const qp=S.questions.find(p=>p.id===cur.q);h+=`<text x="${X(qp.x)}" y="${Y(qp.y)+6}" font-size="20" text-anchor="middle" fill="#191919">★</text></svg>`;
 box.innerHTML=h;note.textContent=`${S.method}. The two axes explain ${(S.explained_variance[0]*100).toFixed(1)}% and ${(S.explained_variance[1]*100).toFixed(1)}% of the variance, so distances here are only a rough picture of the 1024-d space. Blue = chunks whose text reached ${cur.c}'s context (${used.size}; gold chunks in context: ${[...gold].filter(g=>used.has(g)).length} of ${gold.size}).`;
 const svg=box.querySelector("svg"),tipFor=e=>{const id=e.target.dataset&&e.target.dataset.c;if(!id){hideTip();return}const a=art(id);showTip(e,`<b>${id}</b> ${gold.has(id)?"<span class='tag gold'>gold</span>":""}<br>${esc(a.o)} · ${a.d} · ${a.c}<br>${esc(a.t)}`)};
 svg.onmousemove=svg.onclick=tipFor;svg.onmouseleave=hideTip;svg.addEventListener("focusin",e=>{const b=e.target.getBoundingClientRect();tipFor({target:e.target,clientX:b.right,clientY:b.bottom})});svg.addEventListener("focusout",hideTip)}
function tl(){$("#tl").innerHTML=D.timeline.map(e=>`<div class="ev ${e.kind}"><div class="when">${esc(e.label||e.t.replace("T"," "))}</div><div class="kind">${e.kind}</div><b>${esc(e.title)}</b><div class="small">${e.html}</div></div>`).join("")}
const TABS=["path","trace","space","graph","timeline"];
function render(){const q=Q[cur.q];$("#qinfo").textContent=`gold answer: ${q.a} · ${q.gold.length} gold chunks`;hideTip();
 $("#qsel").value=cur.q;$("#csel").value=cur.c;
 document.querySelectorAll("nav button").forEach(x=>{const on=x.dataset.tab===tab;x.classList.toggle("on",on);x.setAttribute("aria-current",on?"page":"false")});
 document.querySelectorAll("section").forEach(s=>s.classList.toggle("on",s.id===tab));
 history.replaceState(null,"",`#tab=${tab}&q=${cur.q}&c=${encodeURIComponent(cur.c)}`);
 if(tab==="path")pathTab();else if(tab==="trace"){grid();detail()}else if(tab==="space")space($("#spacebox"),$("#spacenote"));else if(tab==="graph")drawGraph($("#graphbox"),cur.c);else tl()}
function readHash(){const raw=location.hash.slice(1).replace(/\+/g,"%2B"),hp=new URLSearchParams(raw);  // a hand-written c=A+ would lose its "+"
 if(Q[hp.get("q")])cur.q=hp.get("q");if(D.conds.includes(hp.get("c")))cur.c=hp.get("c");if(TABS.includes(hp.get("tab")))tab=hp.get("tab");render()}
addEventListener("hashchange",readHash);
let resized;addEventListener("resize",()=>{clearTimeout(resized);resized=setTimeout(()=>{if(tab==="path"||tab==="graph")render()},150)});
readHash();
</script></body></html>"""


SPACE_LEGEND = """<span><i class="dot" style="background:#c9c9c9"></i>chunk</span><span><i class="dot" style="background:var(--s1)"></i>in the selected condition's context</span><span><i class="dot" style="background:#fff;border:2px solid var(--s2)"></i>gold evidence chunk</span><span>★ question</span>"""
GRAPH_LEGEND = """<span><i class="dot" style="background:var(--ent)"></i>entity</span><span><i class="sq" style="background:var(--s1)"></i>chunk</span><span><i class="sq dia" style="background:var(--meta)"></i>metadata node (C+meta)</span><span><i class="sq art"></i>article (A / A+ document view)</span><span><i class="sq gold"></i>gold chunk</span><span><i class="ln"></i>relation between entities</span><span><i class="ln dash"></i>entity to its source chunk</span><span>strong colour = in the context, pale = not sent</span>"""


def build_explorer():
    data = json.dumps(explorer_data(), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    doc = EXPLORER_HTML.replace("__SPACE_LEGEND__", SPACE_LEGEND).replace("__GRAPH_LEGEND__", GRAPH_LEGEND)
    for mark, name in (("__STYLE__", "explorer_view.css"), ("__MODEL__", "explorer_model.js"), ("__VIEW__", "explorer_view.js")):
        doc = doc.replace(mark, (STUDY / "scripts" / name).read_text(encoding="utf-8"))
    doc = doc.replace("__AUTHOR__", esc(EXP.get("author", ""))).replace("__DATA__", data)
    (RES / "explorer.html").write_text(doc, encoding="utf-8")
    return len(doc)


def main():
    comp = write_figures()
    n_rep = build_report()
    n_exp = build_explorer()
    print({"figures": ["fig3_accuracy", "fig4_retrieval", "fig5_types", "fig6_context"],
           "context_composition": {c: {k: round(v, 3) for k, v in d.items()} for c, d in comp.items()},
           "report_bytes": n_rep, "explorer_bytes": n_exp})


if __name__ == "__main__":
    main()
