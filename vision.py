"""Visual greenwashing cues. They describe how a pack looks, not whether it is green."""
import numpy as np
from PIL import ImageDraw

# Zero-shot detector (Google OWL-ViT, Apache-2.0): finds things from a text prompt, no training needed.
MODEL = "google/owlvit-base-patch32"
CUES = {"a green leaf": "leaf", "a tree": "tree", "planet earth": "globe", "a water drop": "water drop",
        "a flower": "flower", "a recycling symbol": "recycling symbol", "a certification seal": "seal"}

def green_share(img):
    """Fraction of pixels that are clearly green."""
    h, s, v = np.asarray(img.convert("HSV").resize((300, 300)), dtype=int).transpose(2, 0, 1)
    return float(((h >= 45) & (h <= 120) & (s > 60) & (v > 40)).mean())

def load_detector():
    from transformers import pipeline
    return pipeline("zero-shot-object-detection", model=MODEL)

def find_cues(img, detector, threshold=0.12):
    hits = detector(img, candidate_labels=list(CUES), threshold=threshold)
    return [{"name": CUES[h["label"]], "score": h["score"], "box": h["box"]} for h in hits[:8]]

def draw_cues(img, cues):
    d = ImageDraw.Draw(img)
    for c in cues:
        b = c["box"]
        d.rectangle([b["xmin"], b["ymin"], b["xmax"], b["ymax"]], outline="#7B2CBF", width=3)
        d.text((b["xmin"] + 4, b["ymin"] + 4), c["name"], fill="#7B2CBF")

def look_vs_proof(share, cues, results):
    """Two 0-100 heuristics: how green it looks, and how well its wording holds up."""
    look = min(100, round(share * 120 + 10 * len(cues)))
    proof = round(100 - sum(r["score"] for r in results) / len(results)) if results else 0
    return look, proof
