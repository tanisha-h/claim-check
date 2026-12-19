from sentence_transformers import SentenceTransformer
import json, re
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
from transformers import pipeline

VAGUE = ["eco-friendly", "environmentally friendly", "green", "sustainable", "natural",
         "clean", "carbon neutral", "climate friendly", "planet friendly", "conscious"]

class Detector:
    def __init__(self, claim_path="models/claim_bert", verify_path="models/verify_best",
                 evidence_path="data/evidence.csv"):
        self.claim = pipeline("text-classification", model=claim_path)
        self.verify = pipeline("text-classification", model=verify_path)
        self.order = json.load(open(f"{verify_path}/order.json"))
        self.evidence = pd.read_csv(evidence_path)
        self.vec = SentenceTransformer("all-MiniLM-L6-v2")
        self.matrix = self.vec.encode(self.evidence["evidence"].tolist(), normalize_embeddings=True)

    def check_evidence(self, text):
        sims = self.matrix @ self.vec.encode(text, normalize_embeddings=True)
        found = []
        for i in sims.argsort()[::-1][:3]:
            if sims[i] < 0.5:          # not related enough
                continue
            ev = self.evidence["evidence"].iloc[i]
            x = {"claim": text, "evidence": ev}
            r = self.verify({"text": x[self.order[0]], "text_pair": x[self.order[1]]},
                            truncation=True, max_length=256)
            r = r[0] if isinstance(r, list) else r
            found.append({"evidence": ev, "label": r["label"], "confidence": r["score"]})
        decided = [f for f in found if f["label"] != "NOT_ENOUGH_INFO"]
        verdict = max(decided, key=lambda f: f["confidence"])["label"] if decided else "NOT_ENOUGH_INFO"
        return verdict, found

    def analyse(self, text):
        r = self.claim(text, truncation=True)[0]
        if r["label"] != "1":
            return {"is_claim": False}
        verdict, found = self.check_evidence(text)
        vague = [w for w in VAGUE if re.search(rf"\b{w}\b", text.lower())]
        has_number = bool(re.search(r"\d", text))
        if verdict == "SUPPORTS" and vague and not has_number:
            verdict = "NOT_ENOUGH_INFO"   # vague claims can't count as supported
        score = 15 * min(len(vague), 2) + (0 if has_number else 20)
        score += {"REFUTES": 50, "NOT_ENOUGH_INFO": 30, "SUPPORTS": 0}[verdict]
        return {"is_claim": True, "risk": score, "verdict": verdict,
                "vague_words": vague, "has_number": has_number, "evidence": found}
