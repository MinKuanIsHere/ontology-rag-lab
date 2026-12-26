"""Generate docs/architecture.svg: the cross-document study pipeline, from subset to report.

Usage: python3 docs/make_architecture_svg.py
"""
from pathlib import Path

W, H = 1400, 856
out: list[str] = []


def t(x, y, s, size=12, fill="#191919", weight="normal", anchor="start", style=""):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
               f'text-anchor="{anchor}"{style} xml:space="preserve">{s}</text>')


def rect(x, y, w, h, fill="#fff", stroke="#bbb", rx=8, sw=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def line(points, color="#555", arrow=True, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    m = ' marker-end="url(#a)"' if arrow else ""
    out.append(f'<polyline points="{" ".join(f"{x},{y}" for x, y in points)}" fill="none" stroke="{color}"{d}{m}/>')


def box(x, y, w, h, title, lines=(), fill="#fff", stroke="#bbb", sw=1, dash=None):
    rect(x, y, w, h, fill=fill, stroke=stroke, sw=sw, dash=dash)
    t(x + 12, y + 20, title, 13, weight="600")
    for i, s in enumerate(lines):
        t(x + 12, y + 37 + i * 15.5, s, 11.5, fill="#444")


def tag(x, y, label):
    w = 10 + 6.4 * len(label)
    rect(x, y - 11, w, 15, fill="#eef0f3", stroke="#9aa3ad", rx=7)
    t(x + w / 2, y, label, 10, fill="#46505a", weight="600", anchor="middle")


out.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
           "font-family=\"system-ui, 'Noto Sans TC', sans-serif\">")
out.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
out.append('<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
           'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#555"/></marker></defs>')
t(W / 2, 26, "Study pipeline: fix the subset, index and retrieve per condition, measure evidence, answer, score", 18,
  weight="600", anchor="middle")
t(W / 2, 45, "Main study only (7 conditions, 80 questions). The follow-up experiment is not shown.", 12,
  fill="#b04a12", anchor="middle")
for x, s in [(20, "① FIX THE SUBSET (hashed)"), (320, "② INDEX (once per condition, cost logged)"),
             (690, "③ RETRIEVE (per question)"), (1000, "④ EVIDENCE REACHED?")]:
    t(x, 64, s, 11.5, fill="#555", weight="700", style=' letter-spacing="0.4"')

# ---- ① subset
box(20, 76, 270, 68, "MultiHop-RAG [1]", ["2,556 questions, 609 news articles", "with outlet, date, category, title"],
    fill="#f2f2f2")
line([(155, 144), (155, 156)])
box(20, 158, 270, 68, "Subset (seed 42)", ["80 questions: 20 per type (inference,", "comparison, temporal, null); 150 articles"],
    fill="#e8f1fc", stroke="#257de0")
line([(155, 226), (155, 238)])
box(20, 240, 270, 84, "Shared chunker", ["512 tokens, overlap 64 (813 chunks)",
                                         "every chunk starts with the header",
                                         "[outlet | date | category | title]"], stroke="#191919", sw=2)
line([(155, 324), (155, 336)])
box(20, 338, 270, 68, "Gold evidence (automatic)", ["each evidence fact -> chunk(s) that",
                                                    "contain its text; null: no evidence"], fill="#e8f1fc", stroke="#257de0")
box(20, 422, 270, 84, "Ontology for C", ["learned by the authors' code from 10", "sampled articles, then fixed cleaning rules:",
                                                  "1,395 classes, 2,264 object properties"], fill="#fff4cc", stroke="#d4a600")

# ---- lanes
lanes_y = {"A": 76, "A+": 140, "B": 204, "C": 268, "Cf": 350, "Cn": 410, "Cm": 470}
LH = 52
line([(290, 282), (305, 282)], arrow=False)
line([(305, 100), (305, lanes_y["Cf"] + 26)], arrow=False)
for k in ["A", "B", "C", "Cf"]:
    line([(305, lanes_y[k] + 26), (318, lanes_y[k] + 26)])
line([(290, 464), (298, 464), (298, 300), (318, 300)], color="#d4a600", dash="4 3")


def lane(key, code, title, idx, retr, color, tint, container, dash=None):
    y = lanes_y[key]
    rect(320, y, 350, LH, fill=tint, stroke=color, dash=dash)
    t(332, y + 20, f'<tspan font-weight="700">{code}</tspan>  {title}', 13)
    t(332, y + 38, idx, 11.5, fill="#444")
    tag(670 - 10 - (10 + 6.4 * len(container)), y + 20, container)
    line([(670, y + LH / 2), (688, y + LH / 2)])
    rect(690, y, 290, LH, fill="#fff", stroke=color, dash=dash)
    t(702, y + 20, retr[0], 12)
    t(702, y + 38, retr[1], 11.5, fill="#444")
    line([(980, y + LH / 2), (1000, y + LH / 2)], arrow=False)


lane("A", "A", "Vector RAG", "embed each chunk (bge-m3) into Qdrant",
     ["exact cosine ranking", "chunks in rank order"], "#257de0", "#e8f1fc", "qdrant")
lane("A+", "A+", "Vector RAG + rerank", "same Qdrant collection as A",
     ["top-20 by cosine -> BGE reranker", "chunks in reranked order"], "#257de0", "#ffffff", "qdrant")
line([(495, lanes_y["A"] + LH), (495, lanes_y["A+"])], color="#257de0", arrow=False, dash="2 2")
lane("B", "B", "GraphRAG 3.3.0", "LLM: free entities, relations, community reports",
     ["local search: entities -> neighbours,", "text units, community reports"], "#7a4fd6", "#efe8fb", "graphrag")
lane("C", "C", "Ontology KG + chunk (authors' code)", "LLM: ontology-typed triples + chunk nodes",
     ["top-50 similar nodes -> PCST", "connected subgraph -> edges as text"], "#1f9d55", "#e5f5ec", "kg")
t(320, 343, "Ablation on C (same code, one change each)", 11, fill="#1f9d55", weight="700")
lane("Cf", "C-free", "", "no ontology: LLM picks node / edge types",
     ["same retrieval as C", "(top-50 nodes -> PCST)"], "#1f9d55", "#ffffff", "kg", dash="5 4")
lane("Cn", "C-nochunk", "", "reuses C's extraction; no chunk nodes",
     ["same retrieval; context has", "no source text"], "#1f9d55", "#ffffff", "kg", dash="5 4")
lane("Cm", "C + meta", "", "C + Article / Outlet / Date / Category nodes",
     ["same retrieval; typed metadata", "paths can join the subgraph"], "#0b7285", "#e3fafc", "kg", dash="5 4")
line([(495, lanes_y["C"] + LH), (495, lanes_y["C"] + LH + 10)], color="#1f9d55", arrow=False, dash="2 2")

# ---- ④ evidence
line([(1000, 102), (1000, lanes_y["Cm"] + 26)], arrow=False)
line([(1000, 300), (1018, 300)])
box(1020, 236, 360, 130, "Provenance + evidence check", [
    "every context item -> its source chunk IDs",
    "evidence recall in context: share of the",
    "question's evidence facts that reached the LLM",
    "complete-evidence rate: all facts reached",
    "ranked chunk list -> Hits@4/10, MAP, MRR@10 [1]"], stroke="#191919", sw=2)

# ---- answer + scoring row
Y = 566
line([(835, lanes_y["Cm"] + LH), (835, Y - 16), (195, Y - 16), (195, Y - 2)])
t(845, Y - 22, "retrieved context, capped at 3,000 tokens (actual size logged)", 11.5, fill="#555")
box(20, Y, 350, 100, "Shared generator: Qwen4-35B-A3B", [
    "same prompt for every condition, temperature 0",
    "first line \"Answer: ...\" (yes / no / name /",
    "\"Insufficient information\"), then cite the",
    "[source ID] of every claim"], stroke="#191919", sw=2)
line([(370, Y + 50), (398, Y + 50)])
box(400, Y, 330, 100, "Scoring", [
    "strict: normalised Answer line = gold",
    "(yes / no / null); contains the gold name",
    "official [1]: any shared word (lenient)",
    "judge (gemma-4-31B-it): disputed names only"])
line([(730, Y + 50), (758, Y + 50)])
box(760, Y, 620, 100, "report.html (academic)  +  explorer.html (interactive)", [
    "evidence recall, accuracy by question type, null abstention, citations, cost per step, Wilson 95% CIs",
    "paired comparisons (exact McNemar, Holm): A vs A+, A+ vs B, A+ vs C, C vs each ablation",
    "explorer: vector space and graphs, trace per question x condition, decision timeline"], fill="#f2f2f2")
line([(1380, 300), (1392, 300), (1392, Y - 8), (1300, Y - 8), (1300, Y - 2)])

rect(20, Y + 118, 1360, 34, fill="#fafafa", stroke="#9aa3ad", rx=6, dash="4 3")
t(34, Y + 140, '<tspan font-weight="700">LiteLLM gateway</tspan>   every LLM, embedding and rerank call from every container '
  'goes through it: step, input, output, tokens (incl. reasoning), latency  ->  traces.jsonl  ->  explorer.html', 12, fill="#333")

FY = Y + 168
rect(20, FY, 1360, 96, fill="#fafafa", stroke="#ddd")
t(34, FY + 24, "Held fixed:", 12.5, weight="700")
t(150, FY + 24, "questions, articles, chunks and metadata header, gold evidence · embedding (bge-m3) · extraction LLM · "
  "generator and prompt · context cap (3,000) · scoring", 12, fill="#333")
t(34, FY + 46, "Varies:", 12.5, weight="700")
t(150, FY + 46, "only the index and the retrieval algorithm (②, ③).  A / A+ / B / C: pipelines.  "
  "C-free / C-nochunk / C + meta: one change each to C.", 12, fill="#333")
t(34, FY + 68, "Containers:", 12.5, weight="700")
for x, tg, txt in [(150, "gateway", "LiteLLM 1.114.2"), (325, "qdrant", "v1.20.4"), (445, "lab", "subset, A, A+, scoring, report"),
                   (720, "graphrag", "graphrag 3.3.0"), (895, "kg", "authors' KG code @ a1d324d + adapter")]:
    tag(x, FY + 68, tg)
    t(x + 10 + 6.4 * len(tg) + 8, FY + 68, txt, 12, fill="#333")
t(34, FY + 88, "[1] Tang &amp; Yang, MultiHop-RAG, COLM 2024 (ODC-BY): data and the official retrieval / answer metrics.", 11, fill="#666")

out.append("</svg>")
Path(__file__).with_name("architecture.svg").write_text("\n".join(out), encoding="utf-8")
print("wrote docs/architecture.svg")
