import html
import numpy as np
import requests
import streamlit as st
from PIL import Image, ImageOps
from eco import flags, read_barcode, lookup, grade

COLORS = {"A+": "#2E6B1F", "A": "#2E6B1F", "B": "#6A8F1F", "C": "#B8860B", "D": "#C0601C", "E": "#A8321C", "F": "#A8321C"}

@st.cache_resource(show_spinner="Loading the text reader...")
def reader():
    import easyocr
    return easyocr.Reader(["en"])

st.title("Eco scan")
st.write("Photograph the barcode, or the ingredient list.")
f = st.camera_input("Camera") if st.toggle("Use my camera") else st.file_uploader("Photo", type=["jpg", "jpeg", "png"])
code = st.text_input("Or type the barcode number").strip()

img = ImageOps.exif_transpose(Image.open(f)).convert("RGB") if f else None
if img and not code:
    code = read_barcode(img) or ""

product = None
if code:
    try:
        product = lookup(code)
        if not product:
            st.info("This product is not in Open Food Facts. Upload a photo of the ingredient list instead.")
    except (requests.RequestException, ValueError):
        st.warning("Could not reach Open Food Facts. Try again, or use an ingredient photo.")

text = (product or {}).get("ingredients_text") or ""
if not text and img:
    img.thumbnail((1600, 1600))
    with st.spinner("Reading the label"):
        text = " ".join(reader().readtext(np.array(img), detail=0))

if product:
    st.subheader(product.get("product_name") or code)
    g = grade(product)
    if g:
        st.html(f'<div style="background:{COLORS[g]};color:#fff;font:800 3rem sans-serif;width:90px;'
                f'text-align:center;border-radius:14px;padding:14px 0">{g}</div>Green-Score (whole product)')
    else:
        st.caption("No Green-Score available for this product.")
    if product.get("packaging"):
        st.write("Packaging:", product["packaging"])
    st.caption("Product data: Open Food Facts, Open Database License.")

if text:
    found = flags(text)
    for x in found:
        c = "#A8321C" if x["level"] == "high" else "#946200"
        st.html(f'<div style="border-left:8px solid {c};padding:6px 12px"><b>{x["name"]}</b><br>'
                f'{x["note"]} <a href="{x["source"]}" target="_blank">Source</a></div>')
    if not found:
        st.info("None of the ingredients on the watch list were found. That does not mean the product has no impact.")
    with st.expander("Text that was checked"):
        st.write(html.escape(text))
