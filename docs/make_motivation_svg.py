"""Generate docs/motivation.svg: why cross-document questions stress each pipeline differently.

Queries, outlets, dates, titles and evidence facts are real (MultiHop-RAG, HF revision 71ac0d0).
Which chunks each pipeline retrieves, and the node / edge types, are drawn by hand to explain the
mechanisms; they are not experimental results. The two "expected to" columns are expectations from
before the run, not findings.

Usage: python3 docs/make_motivation_svg.py
"""
from html import escape
from pathlib import Path

W, H = 1500, 1200
out: list[str] = []
DOC = {"V": ("#d9480f", "The Verge", "2023-09-28"), "T1": ("#a61e4d", "TechCrunch", "2023-10-01"),
       "T2": ("#5c940d", "TechCrunch", "2023-10-07")}


def t(x, y, s, size=12, fill="#191919", weight="normal", anchor="start", italic=False, raw=False):
    sty = ' font-style="italic"' if italic else ""
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
               f'text-anchor="{anchor}"{sty} xml:space="preserve">{s if raw else escape(s)}</text>')


def rect(x, y, w, h, fill="#fff", stroke="#bbb", rx=6, sw=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def ln(x1, y1, x2, y2, color="#555", dash=None, arrow=False, sw=1.3):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    m = ' marker-end="url(#a)"' if arrow else ""
    out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}"{d}{m}/>')


def circle(x, y, r, fill, stroke, label="", fs=10, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{d}/>')
    for i, part in enumerate(label.split("\n")):
        t(x, y + 4 + (i - label.count("\n") / 2) * 12, part, fs, anchor="middle")


def chip(x, y, doc, label=None, w=34, h=20, bold=False):
    color = DOC[doc][0]
    rect(x, y, w, h, fill=color if bold else "#fff", stroke=color, rx=4, sw=2 if bold else 1.2)
    t(x + w / 2, y + 14, label or doc, 10, fill="#fff" if bold else color, weight="700", anchor="middle")


out.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
           "font-family=\"system-ui, 'Noto Sans TC', sans-serif\">")
out.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
out.append('<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" '
           'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#555"/></marker></defs>')
t(W / 2, 32, "When the answer is spread across documents: what each pipeline has to connect", 20, weight="600", anchor="middle")
t(W / 2, 53, "Queries, outlets, dates and evidence are real (MultiHop-RAG [1]). What each pipeline retrieves below is drawn "
  "by hand to explain the mechanism; it is not an experimental result.", 12, fill="#b04a12", anchor="middle")

# ================= 1. a real inference query =================
t(20, 84, "① ONE QUESTION, THREE ARTICLES", 12, fill="#555", weight="700")
rect(300, 66, 900, 46, fill="#191919", stroke="#191919", rx=12)
t(750, 85, "\u201cWho is the individual in the crypto industry facing a criminal trial on fraud and conspiracy charges,",
  12, fill="#fff", anchor="middle")
t(750, 102, "as reported by both The Verge and TechCrunch, and accused of committing fraud for personal gain?\u201d",
  12, fill="#fff", anchor="middle")
cards = [
    ("V", "The FTX trial is bigger than Sam Bankman-Fried", "technology",
     ["\u201cBefore his fall, Bankman-Fried made himself out to be", "the Good Boy of crypto \u2014 the trustworthy face \u2026\u201d"], "who he is"),
    ("T1", "SBF\u2019s trial starts soon, but how did he \u2014 and FTX \u2014 get here", "technology",
     ["\u201cThe highly anticipated criminal trial for Sam Bankman-", "Fried, former CEO of bankrupt crypto exchange FTX \u2026\u201d"], "the criminal trial"),
    ("T2", "Sam Altman backs teens\u2019 startup, Google unveils the Pixel 8 \u2026", "technology",
     ["\u201cThe prosecution painted Bankman-Fried as someone who", "knowingly committed fraud to achieve great wealth \u2026\u201d"], "fraud for personal gain"),
]
for i, (doc, title, cat, fact, piece) in enumerate(cards):
    x = 30 + i * 485
    color, src, date = DOC[doc]
    rect(x, 120, 465, 140, fill="#fff", stroke=color, sw=2, rx=8)
    rect(x, 120, 465, 26, fill=color, stroke=color, rx=8)
    rect(x, 136, 465, 10, fill=color, stroke=color, rx=0)
    t(x + 12, 138, f"{src}  \u00b7  {date}  \u00b7  {cat}", 12, fill="#fff", weight="700")
    t(x + 453, 138, f"doc {doc}", 11, fill="#fff", anchor="end")
    t(x + 12, 166, title[:66], 12, weight="600")
    for k, line in enumerate(fact):
        t(x + 12, 190 + k * 17, line, 11.5, fill="#333", italic=True)
    t(x + 12, 246, f"supplies: {piece}", 11.5, fill=color, weight="700")
    ln(x + 232, 260, 750, 288, color=color, arrow=True)
rect(400, 290, 700, 32, fill="#e9f7ef", stroke="#2b8a3e", rx=16)
t(750, 311, "Answer: Sam Bankman-Fried  \u2014  needs all three articles, and to see they describe one person",
  12, fill="#2b8a3e", weight="700", anchor="middle")

# ================= 2. how each pipeline connects documents =================
t(20, 356, "② HOW EACH PIPELINE CONNECTS DOCUMENTS", 12, fill="#555", weight="700")
for x, s in [(470, "what links the three articles"), (760, "expected to help when"), (1120, "expected to fail when")]:
    t(x, 356, s.upper(), 11, fill="#888", weight="700")
t(760, 340, "Both columns below are expectations from before the run, not findings. The results are in section 8.", 12,
  fill="#b04a12")
LANES = [("A / A+", "Vector RAG\n(+ rerank)", "#257de0"), ("B", "GraphRAG", "#7a4fd6"),
         ("C", "Ontology KG\n+ chunk", "#1f9d55"), ("C + meta", "Ontology KG\n+ metadata", "#0b7285")]
ly = [366, 494, 622, 750]
LH = 118
for (code, name, color), y in zip(LANES, ly):
    rect(10, y, W - 20, LH, fill="#fff", stroke="#e3e3e3", rx=10)
    rect(20, y + 10, 130, LH - 20, fill=color, stroke=color, rx=8)
    t(85, y + 46, code, 20 if len(code) < 4 else 16, fill="#fff", weight="700", anchor="middle")
    for k, part in enumerate(name.split("\n")):
        t(85, y + 68 + k * 14, part, 11.5, fill="#fff", weight="600", anchor="middle")

# lane A
y = ly[0]
t(170, y + 22, "nothing: each chunk (with its article header) is matched on its own", 11.5, fill="#444")
for col, doc in enumerate(["V", "T1", "T2"]):
    for k in range(4):
        hot = doc == "T2" and k < 3
        chip(170 + col * 150 + k * 36, y + 36, doc, label=f"{doc}" if k == 0 else "\u00b7", w=32, bold=hot)
t(170, y + 76, "top-3 by similarity (bold) can all come from one article (T2):", 11.5)
t(170, y + 93, "\u201cfraud\u201d and \u201ccrypto\u201d repeat there, The Verge piece is never retrieved", 11.5, fill="#c92a2a")
t(760, y + 40, "the wording of the question matches", 11.5)
t(760, y + 57, "one passage closely; A+'s reranker reads", 11.5)
t(760, y + 74, "question and passage together", 11.5)
t(1120, y + 40, "top-k fills with passages from the same", 11.5)
t(1120, y + 57, "article; the 2nd and 3rd document never", 11.5)
t(1120, y + 74, "enter the context", 11.5)

# lane B
y = ly[1]
t(170, y + 22, "one entity node shared by all articles (same name \u2192 merged); outlets may become entities", 11.5, fill="#444")
circle(380, y + 66, 38, "#efe8fb", "#7a4fd6", "SAM\nBANKMAN-\nFRIED", fs=9)
for k, doc in enumerate(["V", "T1", "T2"]):
    cx = 180 + k * 60
    chip(cx, y + 88, doc, w=40)
    ln(cx + 40, y + 96, 343, y + 78, color=DOC[doc][0], dash="3 2")
circle(490, y + 58, 18, "#fff", "#aaa", "SBF", fs=9, dash="3 2")
t(490, y + 94, "alias not merged", 10, fill="#888", anchor="middle")
rect(560, y + 38, 160, 50, fill="#faf7fe", stroke="#7a4fd6", rx=5)
t(570, y + 56, "community report", 11, fill="#7a4fd6", weight="600")
t(570, y + 74, "\u201cFTX collapse \u2026\u201d", 10.5, fill="#555", italic=True)
t(760, y + 40, "a shared entity pulls passages from", 11.5)
t(760, y + 57, "every article that mentions it", 11.5)
t(1120, y + 40, "names differ across outlets (SBF vs", 11.5)
t(1120, y + 57, "Sam Bankman-Fried) and are not merged;", 11.5)
t(1120, y + 74, "reports use the context budget", 11.5)

# lane C
y = ly[2]
t(170, y + 22, "typed entities from the ontology, with chunk nodes pointing back to text", 11.5, fill="#444")
circle(300, y + 70, 36, "#e5f5ec", "#1f9d55", "Person\nBankman-\nFried", fs=9)
circle(450, y + 56, 22, "#e5f5ec", "#1f9d55", "Event\ntrial", fs=8.5)
circle(450, y + 98, 18, "#e5f5ec", "#1f9d55", "Org\nFTX", fs=8)
ln(336, y + 62, 426, y + 57, color="#1f9d55", arrow=True)
ln(334, y + 82, 430, y + 96, color="#1f9d55", arrow=True)
t(345, y + 54, "defendantIn", 9.5, fill="#1f9d55", weight="600")
t(342, y + 104, "ceoOf", 9.5, fill="#1f9d55", weight="600")
for k, doc in enumerate(["V", "T1", "T2"]):
    cx, cy = 560 + k * 52, y + 72
    out.append(f'<polygon points="{cx},{cy - 16} {cx + 20},{cy} {cx},{cy + 16} {cx - 20},{cy}" fill="#fff" stroke="{DOC[doc][0]}" stroke-width="1.6"/>')
    t(cx, cy + 4, doc, 9.5, fill=DOC[doc][0], weight="700", anchor="middle")
ln(540, y + 72, 338, y + 72, color="#888", dash="4 3", arrow=True)
t(760, y + 40, "typed relations (defendant in, CEO of) link", 11.5)
t(760, y + 57, "facts from different articles into one", 11.5)
t(760, y + 74, "path, and chunk nodes carry the source text", 11.5)
t(1120, y + 40, "the ontology lacks the right types, or the", 11.5)
t(1120, y + 57, "subgraph is so large that its text does", 11.5)
t(1120, y + 74, "not fit the context budget", 11.5)

# lane C + meta
y = ly[3]
t(170, y + 22, "C plus metadata stored as typed nodes, built from the data fields (not extracted)", 11.5, fill="#444")
for k, doc in enumerate(["V", "T1", "T2"]):
    ry = y + 32 + k * 26
    color, src, date = DOC[doc]
    rect(170, ry, 170, 22, fill="#e3fafc", stroke="#0b7285", rx=4)
    t(180, ry + 15, f"Article {doc}", 10.5, fill="#0b7285", weight="700")
    t(330, ry + 15, date, 10, fill="#555", anchor="end")
rect(560, y + 36, 100, 22, fill="#fff", stroke="#0b7285", rx=11)
t(610, y + 51, "The Verge", 10.5, fill="#0b7285", weight="600", anchor="middle")
rect(560, y + 78, 100, 22, fill="#fff", stroke="#0b7285", rx=11)
t(610, y + 93, "TechCrunch", 10.5, fill="#0b7285", weight="600", anchor="middle")
ln(340, y + 43, 558, y + 47, color="#0b7285", dash="3 2", arrow=True)
ln(340, y + 69, 558, y + 86, color="#0b7285", dash="3 2", arrow=True)
ln(340, y + 95, 558, y + 91, color="#0b7285", dash="3 2", arrow=True)
t(450, y + 112, "publishedBy / publishedOn / inCategory", 10, fill="#0b7285", anchor="middle")
t(760, y + 40, "the question names outlets or dates; a typed", 11.5)
t(760, y + 57, "path (Article \u2192 TechCrunch, Article \u2192 date)", 11.5)
t(760, y + 74, "could work better than the same header text", 11.5)
t(1120, y + 40, "metadata nodes add edges that crowd the", 11.5)
t(1120, y + 57, "subgraph; a question with no outlet or", 11.5)
t(1120, y + 74, "date gains nothing from them", 11.5)

# ================= 3. temporal query: metadata =================
y0 = 890
t(20, y0, "③ ORDER IN TIME LIVES IN METADATA", 12, fill="#555", weight="700")
rect(10, y0 + 10, W - 20, 250, fill="#fafafa", stroke="#e3e3e3", rx=10)
t(30, y0 + 38, "\u201cWas the news about Taylor Swift\u2019s relationship with Travis Kelce inconsistent with the later report from",
  12, italic=True)
t(30, y0 + 56, "The Independent - Life and Style on December 6, 2023?\u201d   Answer: no", 12, italic=True)
ax0, ax1, axy = 60, 860, y0 + 140
ln(ax0, axy, ax1, axy, color="#555", arrow=True)
for label, xx in [("Oct 2023", 80), ("Nov 2023", 340), ("Dec 2023", 600)]:
    t(xx, axy + 20, label, 11, fill="#666")
events = [(170, "CBSSports.com", "2023-10-12", "sports", "\u201cSwift-Kelce timeline \u2026\u201d"),
          (530, "The Independent", "2023-11-25", "entertainment", "\u201cKelce invited the singer \u2026\u201d"),
          (640, "The Independent", "2023-12-06", "entertainment", "\u201cnothing to hide \u2026\u201d (the later report)")]
for k, (xx, src, date, cat, fact) in enumerate(events):
    up = k % 2 == 0
    out.append(f'<circle cx="{xx}" cy="{axy}" r="7" fill="{"#0b7285" if k == 2 else "#fff"}" stroke="#0b7285" stroke-width="2"/>')
    ty = axy - 62 if up else axy + 38
    t(xx, ty, f"{src} \u00b7 {date}", 11.5, weight="700", anchor="middle", fill="#0b7285" if k == 2 else "#191919")
    t(xx, ty + 16, f"{cat}  {fact}", 10.5, fill="#555", anchor="middle")
rect(900, y0 + 74, 570, 170, fill="#fff", stroke="#0b7285", rx=8)
t(916, y0 + 98, "Every pipeline gets the metadata", 13, weight="700", fill="#0b7285")
for k, line in enumerate([
        "\u2022 \u201cLater\u201d and \u201cThe Independent\u201d are answered by the article\u2019s date",
        "   and outlet: document metadata, often absent from the body text.",
        "\u2022 So every chunk, in every pipeline, starts with the same header:",
        "   [The Independent | 2023-12-06 | entertainment | title]",
        "\u2022 C + meta adds one thing: the same metadata also stored as",
        "   typed graph nodes, to test structure against plain text.",
        ""]):
    t(916, y0 + 122 + k * 17, line, 11.5)

t(20, H - 18, "[1] Y. Tang, Y. Yang. MultiHop-RAG: Benchmarking Retrieval-Augmented Generation for Multi-Hop Queries. "
  "COLM 2024 (dataset: ODC-BY). doc V / T1 / T2 = the three evidence articles above.", 11, fill="#666")
out.append("</svg>")
Path(__file__).with_name("motivation.svg").write_text("\n".join(out), encoding="utf-8")
print("wrote docs/motivation.svg")
