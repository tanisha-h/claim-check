from assets import ensure_assets
ensure_assets()
import json, re
import pandas as pd, faiss
from sentence_transformers import SentenceTransformer
from transformers import pipeline

MIN_SIM, MIN_CONF = 0.5, 0.75
REG = "regulation/guideline"

VAGUE = ["eco-friendly", "eco friendly", "environmentally friendly", "environment friendly",
         "eco-conscious", "green", "clean", "sustainable", "natural", "planet friendly",
         "planet-friendly", "climate friendly", "climate-friendly", "carbon neutral",
         "net zero", "earth friendly"]
ABSOLUTE = ["100%", "zero", "completely", "totally", "entirely", "fully"]
CERTS = ["fsc", "iso", "energy star", "ecomark", "bis", "third-party", "third party", "certified",
         "verified", "audited", "assured", "assurance", "ecolabel", "green seal"]
SCOPE = ["scope 1", "scope 2", "scope 3", "packaging", "product", "operations", "manufacturing",
         "across", "life cycle", "lifecycle", "supply chain", "plants", "factories", "facilities"]

def has(word, text):
    return re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text) is not None

def decompose(s):
    parts = [p.strip(" ,.") for p in re.split(r";|,? and ", s)]
    return parts if len(parts) > 1 and all(len(p.split()) >= 5 for p in parts) else [s]

def clean_page(p):
    try:
        return int(p)
    except (ValueError, TypeError):
        return ""

class Engine:
    def __init__(self, claim_path="models/claim_bert", verify_path="models/verify_best"):
        self.claim = pipeline("text-classification", model=claim_path)
        self.verify = pipeline("text-classification", model=verify_path)
        self.order = json.load(open(f"{verify_path}/order.json"))
        self.chunks = pd.read_csv("data/evidence_chunks.csv").fillna("")
        self.index = faiss.read_index("data/evidence.faiss")
        self.embed = SentenceTransformer("all-MiniLM-L6-v2")
        self.types = list(self.chunks["type"].unique())

    def retrieve(self, claim, k_each=3):
        qv = self.embed.encode([claim], normalize_embeddings=True).astype("float32")
        scores, ids = self.index.search(qv, len(self.chunks))
        found = {t: [] for t in self.types}
        for sc, i in zip(scores[0], ids[0]):
            t = self.chunks.at[i, "type"]
            if len(found[t]) < k_each:
                r = self.chunks.iloc[i]
                found[t].append({"similarity": float(sc), "type": t, "title": r.title,
                                 "date": r.date or "not stated", "page": clean_page(r.page),
                                 "url": r.url, "text": r.text})
            if all(len(v) >= k_each for v in found.values()):
                break
        return found

    def judge(self, claim, excerpt):
        x = {"claim": claim, "evidence": excerpt}
        r = self.verify({"text": x[self.order[0]], "text_pair": x[self.order[1]]},
                        truncation=True, max_length=256)
        r = r[0] if isinstance(r, list) else r
        return r["label"], float(r["score"])

    def assess(self, claim):
        found = self.retrieve(claim)
        supporting, contradicting = [], []
        for t in self.types:
            if t == REG:
                continue
            for e in found[t]:
                if e["similarity"] < MIN_SIM:
                    continue
                label, conf = self.judge(claim, e["text"])
                e = {**e, "label": label, "confidence": conf}
                if conf >= MIN_CONF and label == "SUPPORTS":
                    supporting.append(e)
                elif conf >= MIN_CONF and label == "REFUTES":
                    contradicting.append(e)
        rules = found.get(REG, [])[:2]

        low = claim.lower()
        vague = [w for w in VAGUE if has(w, low)]
        absolute = [w for w in ABSOLUTE if has(w, low)]
        checks = {"Figures": bool(re.search(r"\d", re.sub(r"\b100\s*%", "", claim))),
                  "Time frame": bool(re.search(r"\b(19|20)\d{2}\b", claim)),
                  "Scope stated": any(has(w, low) for w in SCOPE),
                  "Third-party certification or verification": any(has(w, low) for w in CERTS)}
        missing = [k for k, v in checks.items() if not v]
        specific = checks["Figures"] or checks["Third-party certification or verification"]
        about_company = any(has(w, low) for w in ["we", "our", "us", "company", "brand"])
        general_fact = bool(supporting) and not about_company

        if contradicting:
            category = "Contradicted by evidence"
        elif vague and not specific and not general_fact:
            category = "Potentially misleading"
        elif supporting and (specific or general_fact):
            category = "Substantiated"
        else:
            category = "Insufficient evidence"

        breakdown = []
        if contradicting: breakdown.append(("Evidence contradicts the claim", 50))
        if vague: breakdown.append((f"Vague generic wording: {', '.join(vague)}", min(15 * len(vague), 30)))
        if absolute: breakdown.append((f"Absolute wording: {', '.join(absolute)}", 10))
        if not checks["Figures"]: breakdown.append(("No figures given", 10))
        if not checks["Third-party certification or verification"]:
            breakdown.append(("No certification or verification mentioned", 10))
        if not checks["Time frame"]: breakdown.append(("No time frame", 5))
        if not checks["Scope stated"]: breakdown.append(("No scope stated", 5))
        if not supporting and not contradicting: breakdown.append(("No relevant evidence found", 10))
        if supporting: breakdown.append(("Supporting evidence found", -20))
        score = max(0, min(100, sum(p for _, p in breakdown)))

        return {"claim": claim, "category": category, "score": score, "breakdown": breakdown,
                "supporting": supporting, "contradicting": contradicting, "rules": rules,
                "missing": missing, "vague": vague, "absolute": absolute, "checks": checks}

    def analyse(self, text):
        r = self.claim(text, truncation=True)[0]
        out = {"is_claim": r["label"] == "1", "text": text, "claim_confidence": float(r["score"])}
        if out["is_claim"]:
            out["claims"] = [self.assess(p) for p in decompose(text)]
        return out
