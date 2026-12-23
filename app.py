import html, io, re, os
import numpy as np
import streamlit as st
import pdfplumber
from PIL import Image, ImageDraw, ImageOps
import lens
from ui import highlight, gauge, chips, bar
from vision import green_share, load_detector, find_cues, draw_cues, look_vs_proof

st.set_page_config(page_title="Claim Check", page_icon="🌿", layout="wide")

COLORS = {"Substantiated": "#4A5B03", "Contradicted by evidence": "#A8321C",
          "Insufficient evidence": "#6B6B5E", "Potentially misleading": "#946200"}
ORDER = list(COLORS)
OCR_SOURCES = ["Greenwashing_Guidelines.pdf"]

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;800&display=swap');
.stApp {background:#FAF8EC;}
footer {display:none;}
.block-container {max-width:1100px; padding-top:1.5rem;}
.stApp, .stApp p, textarea, button {font-family:'Syne',sans-serif;}
[data-testid="stExpander"] details, [data-testid="stExpander"] summary {background:#fff !important;}
[data-testid="stExpander"] *, [data-testid="stWidgetLabel"] * {color:#23260F !important;}
textarea {background:#fff !important; color:#23260F !important;}
.hero {background:#5F7304; border-radius:18px; padding:44px;}
.hero h1 {color:#FAF8EC; font:800 clamp(2.4rem,6vw,4rem)/1 'Syne',sans-serif; text-transform:uppercase; padding:0;}
.hero p {color:#FAF8EC; font-size:1.2rem; margin-top:14px;}
.stButton button {background:#151510; color:#fff; border:0; border-radius:40px; padding:.6rem 2.2rem;}
.stat {background:#fff; border-radius:10px; padding:14px 16px; color:#23260F;}
.stat b {display:block; font:800 2.2rem/1 'Syne',sans-serif;}
.stat span {font-size:.9rem;}
.result {border-top:1px solid #C9C7AE; padding:26px 0 6px; display:flex; flex-wrap:wrap; gap:24px; color:#23260F;}
.score {flex:0 0 150px; font:800 3.4rem/1 'Syne',sans-serif;}
.score small {display:block; font-size:.85rem; font-weight:600;}
.body {flex:1 1 380px;}
.claim {font-size:1.3rem; font-weight:600; margin:10px 0;}
.pill {display:inline-block; color:#fff; border-radius:30px; padding:3px 14px; font-size:.85rem;}
.ev {background:#fff; border-left:4px solid #5F7304; padding:10px 14px; margin:8px 0; color:#23260F; font-size:.95rem;}
.ev a {color:#5F7304;}
</style>""", unsafe_allow_html=True)

st.html('<div class="hero"><h1>Green, or just talk?</h1>'
        '<p>Check environmental claims in text, images and sustainability reports against evidence.</p></div>')

@st.cache_resource(show_spinner="Loading models (first run only)...")
def get_engine():
    from engine import Engine
    return Engine()

@st.cache_resource(show_spinner="Loading rule checker...")
def get_checker():
    from compliance import Checker
    return Checker(get_engine())

@st.cache_resource(show_spinner="Loading the material model...")
def get_material():
    from material import Material
    return Material()

@st.cache_resource(show_spinner="Loading the text reader...")
def get_reader():
    import easyocr, torch
    return easyocr.Reader(["en"], gpu=torch.cuda.is_available())

@st.cache_resource(show_spinner="Loading the symbol finder...")
def get_detector():
    return load_detector()

def split_sentences(text, min_words=5):
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = "\n".join(l for l in text.splitlines()
                     if not re.match(r"\s*(claim\s*\d|test input|copy claim|source:)", l, re.I))
    out = []
    for s in re.split(r"(?<=[.!?])\s+|\n+", text):
        s = " ".join(s.split())
        if min_words <= len(s.split()) <= 60:
            out.append(s)
    return out

def assess_claims(sents, engine, limit=40, force=False):
    from engine import decompose
    preds = engine.claim(sents, batch_size=32, truncation=True) if sents else []
    cands = list(dict.fromkeys(s for s, p in zip(sents, preds) if force or p["label"] == "1"))[:limit]
    results, bar = [], st.progress(0.0, text="Checking claims against the evidence library")
    for i, s in enumerate(cands):
        for p in decompose(s):
            c = engine.assess(p)
            c["flags"] = get_checker().check(p)
            results.append(c)
        bar.progress((i + 1) / len(cands), text=f"Checked {i + 1} of {len(cands)} claims")
    bar.empty()
    return results

def explain(c):
    base = {"Substantiated": "Relevant evidence supports this claim and it gives detail that can be checked.",
            "Contradicted by evidence": "Evidence in the library points the other way.",
            "Potentially misleading": "The wording is vague or absolute and gives little that can be checked.",
            "Insufficient evidence": "The library has no close evidence either way, so the claim is neither proven nor disproven."}[c["category"]]
    if c["missing"]:
        base += " Missing detail: " + ", ".join(m.lower() for m in c["missing"]) + "."
    return base

def evidence_block(e):
    esc = html.escape
    bits = [f"<b>{esc(e['title'])}</b>", esc(str(e["date"]))]
    if e.get("page") not in ("", None):
        bits.append(f"page {e['page']}")
    if e["title"] in OCR_SOURCES:
        bits.append("OCR text")
    if "label" in e:
        bits.append(f"{e['label'].replace('_', ' ').title()} ({e['confidence']:.0%})")
    if e.get("url"):
        bits.append(f'<a href="{esc(e["url"])}" target="_blank">source</a>')
    return f'<div class="ev">{" · ".join(bits)}<br><i>“{esc(e["text"])}”</i></div>'

def show_list(items, empty):
    if not items:
        st.write(empty)
    for e in items:
        st.html(evidence_block(e))

def show_flags(flags):
    if not flags:
        st.write("No guideline red flags triggered by the wording of this claim.")
    for f in flags:
        st.markdown(f"**{f['title']}.** {f['why']}")
        st.html(evidence_block(f["passage"]))
    st.caption("Flags come from simple wording rules. Each is linked to the closest passage in the guideline "
               "documents so you can read the rule yourself. This is not legal advice.")

def card(c):
    col = COLORS[c["category"]]
    st.html(f'<div class="result">{gauge(c["score"], col)}'
            f'<div class="body"><span class="pill" style="background:{col}">{c["category"]}</span>'
            f'<div class="claim">{highlight(c["claim"], c["vague"] + c["absolute"])}</div>'
            f'{chips(c["checks"])}</div></div>')
    if c.get("material"):
        st.info(f"**Packaging check: {c['material']['status']}.** {c['material']['note']}")
    with st.expander("Why this result?"):
        st.write(explain(c))
        t1, t2, t3, t4, t5 = st.tabs(["Supporting", "Contradicting", "Rules that apply",
                                      "Score breakdown", "Compliance flags"])
        with t5:
            show_flags(c.get("flags", []))
        with t1:
            show_list(c["supporting"], "No supporting evidence found in the library.")
        with t2:
            show_list(c["contradicting"], "No contradicting evidence found in the library.")
        with t3:
            show_list(c["rules"], "No relevant rules found.")
        with t4:
            for why, pts in c["breakdown"]:
                st.write(f"**{pts:+d}**  {why}")
            st.write("**Checklist:** " + "; ".join(f"{k}: {'yes' if v else 'no'}" for k, v in c["checks"].items()))
            st.caption("A rule-based risk indicator from 0 to 100. It is not a probability that the claim is true or false.")

def build_report(results):
    import datetime
    esc = html.escape
    parts = [f"<html><head><meta charset='utf-8'><title>Claim Check report</title></head>"
             f"<body style='font-family:sans-serif;max-width:850px;margin:30px auto'>"
             f"<h1>Claim Check report</h1><p>Generated {datetime.date.today()}. "
             f"Decision support from models and rules over a small evidence library. Not legal advice.</p>"]
    for c in sorted(results, key=lambda r: -r["score"]):
        parts.append(f"<hr><h3>{esc(c['category'])} (risk indicator {c['score']}/100)</h3><p><b>{esc(c['claim'])}</b></p>")
        parts.append("<p>" + esc(explain(c)) + "</p>")
        if c.get("flags"):
            parts.append("<p><b>Guideline red flags:</b></p><ul>")
            for f in c["flags"]:
                p = f["passage"]
                parts.append(f"<li>{esc(f['title'])}: {esc(f['why'])} <i>See {esc(p['title'])}, page {p['page']}.</i></li>")
            parts.append("</ul>")
        parts.append("<p><b>Score breakdown:</b> " + "; ".join(f"{esc(w)} ({pts:+d})" for w, pts in c["breakdown"]) + "</p>")
        for label, items in (("Supporting evidence", c["supporting"]), ("Contradicting evidence", c["contradicting"])):
            for e in items:
                parts.append(f"<p><b>{label}:</b> {esc(e['title'])}, {esc(str(e['date']))}, page {e['page']}: "
                             f"<i>{esc(e['text'])}</i></p>")
    return "".join(parts) + "</body></html>"

def show_results(out):
    results = out["results"]
    if out.get("image") is not None:
        lens.show(out["image"], out["spots"])
    if out.get("share") is not None:
        look, proof = look_vs_proof(out["share"], out["cues"], results)
        st.html(bar("How green it looks", look, "#5F7304") + bar("How well the words hold up", proof, "#946200"))
        if look - proof >= 30:
            st.warning("Looks greener than its wording supports.")
        if out["cues"]:
            st.caption("Spotted: " + ", ".join(sorted({c["name"] for c in out["cues"]})))
    if out.get("material"):
        st.markdown("**Material check (image model).** " + ", ".join(f"{l} {p:.0%}" for l, p in out["material"]))
        st.caption("An observation from a model trained on waste photos. It cannot prove whether a product is recyclable or eco-friendly.")
    if not results:
        st.info("No environmental claims found.")
        return
    cols = st.columns(4)
    for col, cat in zip(cols, ORDER):
        with col:
            n = sum(r["category"] == cat for r in results)
            st.html(f'<div class="stat" style="border-top:6px solid {COLORS[cat]}"><b>{n}</b><span>{cat}</span></div>')
    st.download_button("Download report (HTML)", build_report(results), "claim_check_report.html", "text/html")
    for c in sorted(results, key=lambda r: -r["score"]):
        card(c)

tab_text, tab_img, tab_pdf = st.tabs(["Text", "Image", "PDF report"])

with tab_text:
    examples = {"Vague": "Our bottle is 100% eco-friendly and good for the planet.",
                "Detailed": "We cut factory water use by 18% between 2021 and 2024, verified by an auditor.",
                "Future promise": "We are committed to becoming net zero across our operations by 2040."}
    for col, (name, sample) in zip(st.columns(3), examples.items()):
        col.button(name, on_click=st.session_state.update, kwargs={"claim_text": sample})
    st.session_state.setdefault("claim_text", "Our packaging is 100% eco-friendly and good for the planet. "
              "We reduced Scope 1 and 2 emissions by 30% between 2020 and 2024, verified by an independent auditor.")
    text = st.text_area("Company statement", height=130, key="claim_text")
    force_all = st.checkbox("Treat every sentence as a claim (skip the claim detector)")
    if st.button("Check claims", key="b_text"):
        engine = get_engine()
        st.session_state["out"] = {"results": assess_claims(split_sentences(text, 3), engine, force=force_all)}

with tab_img:
    f = st.file_uploader("Photo of packaging, an advert or a screenshot", type=["jpg", "jpeg", "png"])
    if st.toggle("Use my camera"):
        f = st.camera_input("Point at a label") or f
    symbols = st.toggle("Find leaves, globes and seals (downloads an extra model)")
    if f and st.button("Scan image", key="b_img"):
        engine, reader = get_engine(), get_reader()
        img = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
        img.thumbnail((1600, 1600))
        with st.spinner("Reading the image"):
            blocks = reader.readtext(np.array(img), paragraph=True)
        mat = get_material().classify(img)
        share = green_share(img)
        cues = []
        if symbols:
            with st.spinner("Looking for green imagery"):
                cues = find_cues(img, get_detector())
        draw, results, spots = ImageDraw.Draw(img), [], []
        for box, block in blocks:
            from engine import VAGUE, ABSOLUTE, has
            sents = split_sentences(block, 2)
            # Short slogans slip past the claim detector, so force those with green wording.
            slogans = [s for s in sents if any(has(w, s.lower()) for w in VAGUE + ABSOLUTE)]
            found = assess_claims(slogans, engine, force=True)
            found += assess_claims([s for s in sents if s not in slogans], engine)
            results += found
            if found:
                worst = max(found, key=lambda r: r["score"])
                pts = [(int(x), int(y)) for x, y in box]
                draw.line(pts + [pts[0]], fill=COLORS[worst["category"]], width=5)
                xs, ys = zip(*pts)
                spots.append({"x0": min(xs), "x1": max(xs), "y0": min(ys), "y1": max(ys),
                              "color": COLORS[worst["category"]],
                              "text": f'{worst["category"]} (risk {worst["score"]}): {worst["claim"]}'})
        from material import check_claim
        for r in results:
            r["material"] = check_claim(r["claim"], mat)
        draw_cues(img, cues)
        spots += [{**c["box"], "x0": c["box"]["xmin"], "x1": c["box"]["xmax"], "y0": c["box"]["ymin"],
                   "y1": c["box"]["ymax"], "color": "#7B2CBF",
                   "text": f'Green imagery: {c["name"]}. A picture is not proof.'} for c in cues]
        st.session_state["out"] = {"results": results, "image": img, "material": mat,
                                   "share": share, "cues": cues, "spots": spots}

with tab_pdf:
    f = st.file_uploader("Sustainability or annual report", type=["pdf"])
    c1, c2 = st.columns(2)
    start = c1.number_input("First page", 1, 1000, 1)
    end = c2.number_input("Last page", 1, 1000, 15)
    st.caption("Reports are long, so scan a section at a time. Up to 40 claims are checked.")
    if f and st.button("Analyse report", key="b_pdf"):
        engine = get_engine()
        text = ""
        with pdfplumber.open(f) as pdf:
            for p in pdf.pages[int(start) - 1:int(end)]:
                text += (p.extract_text() or "") + "\n\n"
        if len(text.strip()) < 50:
            st.warning("No readable text found. This may be a scanned PDF.")
        else:
            st.session_state["out"] = {"results": assess_claims(split_sentences(text), engine)}

if "out" in st.session_state:
    st.divider()
    show_results(st.session_state["out"])

st.caption("Student project. Verdicts come from models and rules over a small evidence library, "
           "so treat them as decision support, not proof.")
