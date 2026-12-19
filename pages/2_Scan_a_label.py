import re
import numpy as np
import streamlit as st
import easyocr
from PIL import Image, ImageDraw, ImageOps
from greenwashing import Detector

@st.cache_resource
def load():
    return easyocr.Reader(["en"]), Detector()

st.title("Scan a label or advert")
file = st.file_uploader("Upload a photo", type=["jpg", "jpeg", "png"])

if file:
    img = ImageOps.exif_transpose(Image.open(file)).convert("RGB")
    img.thumbnail((1600, 1600))
    with st.spinner("Reading the image"):
        reader, detector = load()
        blocks = reader.readtext(np.array(img), paragraph=True)

    draw = ImageDraw.Draw(img)
    results = []
    for box, text in blocks:
        for s in re.split(r"(?<=[.!?])\s+", text):
            r = detector.analyse(s)
            if not r["is_claim"]:
                continue
            risk = min(r["risk"], 100)
            color = "#A8321C" if risk >= 60 else "#D99000" if risk >= 30 else "#4A7A03"
            points = [(int(x), int(y)) for x, y in box]
            draw.line(points + [points[0]], fill=color, width=5)
            results.append((risk, s, r["verdict"]))

    st.image(img)
    if not results:
        st.info("No environmental claims found. Try a sharper photo with larger text.")
    for risk, s, verdict in sorted(results, reverse=True):
        st.write(f"**Risk {risk}/100** ({verdict.replace('_', ' ').lower()})")
        st.text(s)
