import re
import numpy as np

REG = "regulation/guideline"
GENERIC = ["eco-friendly", "eco friendly", "environmentally friendly", "environment friendly",
           "eco-conscious", "green", "clean", "sustainable", "natural", "planet friendly",
           "planet-friendly", "climate friendly", "climate-friendly", "earth friendly",
           "carbon neutral", "net zero"]
ABSOLUTE = ["100%", "zero", "completely", "totally", "entirely", "fully",
            "pollution-free", "chemical-free", "waste-free", "guaranteed"]
CERTW = ["certified", "approved by", "endorsed", "accredited", "award", "ecolabel",
         "eco-label", "seal", "recognised by", "recognized by"]
SCOPE = ["scope 1", "scope 2", "scope 3", "packaging", "product", "operations", "manufacturing",
         "across", "life cycle", "lifecycle", "supply chain", "plants", "factories", "facilities"]
COMP = (r"\b(greener|cleaner|more sustainable|more eco|better for the (planet|environment)|"
        r"less (impact|waste|emissions|plastic|carbon)|compared (to|with)|"
        r"than (our|other|previous|competitor|conventional|regular|traditional))\b")

def has(word, text):
    return re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text) is not None

def _generic(c, low): return any(has(w, low) for w in GENERIC)
def _absolute(c, low):
    low = low.replace("net zero", "")
    return any(has(w, low) for w in ABSOLUTE)
def _aspirational(c, low):
    return bool(re.search(r"\b(will|aims? to|committed to|pledges? to|plans? to|target|goal|aspires? to)\b", low)
                or re.search(r"\bby 20[3-5]\d\b", low))
def _comparative(c, low):
    return bool(re.search(COMP, low)) and not re.search(r"\b(19|20)\d{2}\b", low)
def _cert(c, low):
    named = re.search(r"\b[A-Z]{2,}\b", c) or re.search(r"energy star|ecomark", low)
    return any(has(w, low) for w in CERTW) and not named
def _scope(c, low):
    return _generic(c, low) and not any(has(w, low) for w in SCOPE)

RULES = [
 {"id": "generic", "test": _generic, "title": "Generic environmental term",
  "why": "Generic words such as ‘eco-friendly’ or ‘green’ need clear supporting detail.",
  "query": "generic terms such as eco-friendly green clean must be supported with disclosure"},
 {"id": "absolute", "test": _absolute, "title": "Absolute claim",
  "why": "Absolute claims need strong data or recognised accreditation behind them.",
  "query": "absolute claims must be substantiated by robust data or credible accreditation"},
 {"id": "aspirational", "test": _aspirational, "title": "Aspirational or future claim",
  "why": "A promise about the future is not evidence of what has been achieved.",
  "query": "aspirational claims about future environmental goals"},
 {"id": "comparative", "test": _comparative, "title": "Comparison without a stated basis",
  "why": "A comparison should say what it is compared against.",
  "query": "comparison with previous product or competitor and the basis of comparison is made clear"},
 {"id": "certification", "test": _cert, "title": "Certification without a named body",
  "why": "Certifications and endorsements should name the body and be verifiable.",
  "query": "certification endorsement seal of approval from recognised independent third party"},
 {"id": "scope", "test": _scope, "title": "General claim without scope",
  "why": "A general claim should say what part of the product or process it covers.",
  "query": "general environmental claim must be based on the full life cycle of the product or service"},
]

MUST = {"generic": "generic terms", "absolute": "absolute", "aspirational": "aspirational",
        "comparative": "compar", "certification": "certif|endorse|seal of", "scope": "life cycle"}

class Checker:
    def __init__(self, engine):
        reg = engine.chunks[engine.chunks["type"] == REG].reset_index(drop=True)
        emb = engine.embed.encode(reg["text"].tolist(), normalize_embeddings=True)
        self.rules = []
        for r in RULES:
            q = engine.embed.encode([r["query"]], normalize_embeddings=True)[0]
            m = reg["text"].str.contains(MUST[r["id"]], case=False, regex=True).values
            sims = np.where(m, emb @ q, -1) if m.any() else emb @ q
            i = int(np.argmax(sims))
            if not m.any():
                print("WARNING: no passage mentions", MUST[r["id"]], "-> drop rule", r["id"])
            row = reg.iloc[i]
            try:
                page = int(row["page"])
            except (ValueError, TypeError):
                page = ""
            self.rules.append({**r, "passage": {
                "title": row["title"], "date": row["date"] or "not stated", "page": page,
                "url": row["url"], "text": row["text"], "similarity": float(emb[i] @ q)}})

    def check(self, claim):
        low = claim.lower()
        return [{"id": r["id"], "title": r["title"], "why": r["why"], "passage": r["passage"]}
                for r in self.rules if r["test"](claim, low)]
