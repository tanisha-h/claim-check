import os
BASE = os.path.dirname(os.path.abspath(__file__))
REPO = "tanisha-h/claim-check-assets"
NEEDED = ["models/claim_bert/config.json", "models/verify_best/config.json", "models/verify_best/order.json",
          "models/material_mobilenet_v3_large.pt", "models/material_classes.json",
          "data/evidence_chunks.csv", "data/evidence.faiss"]

def ensure_assets():
    os.chdir(BASE)
    if all(os.path.exists(p) for p in NEEDED):
        return
    from huggingface_hub import snapshot_download
    snapshot_download(repo_id=REPO, repo_type="model", local_dir=BASE)
    missing = [p for p in NEEDED if not os.path.exists(p)]
    if missing:
        raise RuntimeError("Model files missing after download: " + ", ".join(missing))
