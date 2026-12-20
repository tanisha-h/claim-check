from assets import ensure_assets
ensure_assets()
import json, re, torch, torch.nn as nn
from torchvision import models, transforms as T

CLASSES = json.load(open("models/material_classes.json"))
NOT_PACKAGING = {"battery", "biological", "clothes", "shoes"}
MIN_CONF = 0.6
ALIASES = {"aluminium": "metal", "aluminum": "metal", "tin": "metal", "steel": "metal"}

class Material:
    def __init__(self):
        m = models.mobilenet_v3_large(weights=None)
        m.classifier[3] = nn.Linear(m.classifier[3].in_features, len(CLASSES))
        m.load_state_dict(torch.load("models/material_mobilenet_v3_large.pt", map_location="cpu"))
        self.model = m.eval()
        self.tf = T.Compose([T.Resize(256), T.CenterCrop(224), T.ToTensor(),
                             T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])

    def classify(self, pil_image):
        with torch.no_grad():
            p = torch.softmax(self.model(self.tf(pil_image.convert("RGB")).unsqueeze(0)), 1)[0]
        top = p.argsort(descending=True)[:3]
        return [(CLASSES[int(i)], float(p[int(i)])) for i in top]

def check_claim(claim, top):
    low = claim.lower()
    label, conf = top[0]
    sure = conf >= MIN_CONF and label not in NOT_PACKAGING
    seen = f"The image looks like {label} ({conf:.0%} confidence)."

    if re.search(r"plastic[- ]free|no plastic|zero plastic|without (any )?plastic|free (of|from) plastic", low):
        if sure and label == "plastic":
            return {"status": "Possible inconsistency",
                    "note": f"The claim says plastic-free, but {seen[0].lower() + seen[1:]}"}
        return {"status": "Cannot confirm",
                "note": "No plastic was detected with confidence. This does not prove the claim."}

    for word in ["glass", "paper", "cardboard", "metal", "aluminium", "aluminum", "tin", "steel"]:
        if re.search(rf"(made (of|from)|in|{word}) ?(a )?(\w+ )?{word}|{word} (packaging|bottle|jar|can|box|container)", low) and word in low:
            target = ALIASES.get(word, word)
            if not sure:
                return {"status": "Cannot confirm", "note": f"The image is not clear enough to check the {word} claim."}
            if label == target:
                return {"status": "Consistent with image", "note": f"The claim mentions {word}. {seen}"}
            return {"status": "Possible inconsistency", "note": f"The claim mentions {word}, but {seen[0].lower() + seen[1:]}"}

    if re.search(r"biodegradable|compostable", low) and sure and label == "plastic":
        return {"status": "Cannot confirm",
                "note": f"{seen} Biodegradable or compostable plastic claims need certification evidence."}
    if re.search(r"recyclable|recycled|recycl", low) and sure:
        return {"status": "Cannot confirm",
                "note": f"{seen} The material alone does not show whether it can be recycled locally."}
    return None
