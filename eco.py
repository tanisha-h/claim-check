"""Environmental view of a product: barcode, Open Food Facts lookup, sourced ingredient notes."""
import re
import requests

DEFOREST = "https://ourworldindata.org/what-has-driven-deforestation-in-the-21st-century"
FOOD = "https://ourworldindata.org/environmental-impacts-of-food"
# pattern, name, level, note, source. Notes are about the crop in general, not this product.
WATCH = [
    (r"palm(?!ito)", "Palm oil", "high", "A known driver of tropical forest loss; rates have fallen in recent years.", DEFOREST),
    (r"beef", "Beef", "high", "The largest single driver of deforestation worldwide.", DEFOREST),
    (r"\bsoy|\bsoya", "Soy", "medium", "Linked to forest clearing; the label rarely says where it was grown.", DEFOREST),
    (r"milk(?! thistle)|whey|butter(?!nut)|cheese|cream(?! of tartar)", "Dairy", "medium",
     "Animal products generally use more land and emit more than most plant foods.", FOOD),
    (r"cocoa|coffee", "Cocoa or coffee", "medium", "Grown in tropical regions where forest clearing is a concern.", DEFOREST),
]

def flags(text):
    low = text.lower()
    low = re.sub(r"(cocoa|shea|peanut) butter|(coconut|soy|oat|almond) (milk|cream)", r"\1\2 ", low)
    return [{"name": n, "level": l, "note": t, "source": s} for p, n, l, t, s in WATCH if re.search(p, low)]

def read_barcode(img):
    import zxingcpp
    for r in zxingcpp.read_barcodes(img):
        if r.text.isdigit():
            return r.text
    return None

def lookup(code):
    """Open Food Facts (ODbL). Returns None if the product is not listed."""
    if not re.fullmatch(r"\d{8,14}", code):
        return None
    r = requests.get(f"https://world.openfoodfacts.org/api/v2/product/{code}.json",
                     params={"fields": "product_name,ingredients_text,environmental_score_grade,ecoscore_grade,packaging"},
                     headers={"User-Agent": "claim-check (github.com/tanisha-h/claim-check)"}, timeout=15)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    d = r.json()
    return d.get("product") if d.get("status") == 1 else None

def grade(product):
    g = str(product.get("environmental_score_grade") or product.get("ecoscore_grade") or "").lower()
    return g.upper().replace("-PLUS", "+") if re.fullmatch(r"a-plus|[a-f]", g) else None
