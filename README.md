# Claim Check: Multimodal Environmental Claim Verification

**Live demo:** (https://greenwashing-d.streamlit.app/) the app may take a minute to wake up and load its models)

Claim Check finds environmental marketing claims in **text, images and PDF sustainability reports**, checks them against an evidence library and India's greenwashing guidelines, and compares packaging photos with what the claim says. It is **decision support for marketing and compliance teams, not a lie detector**.

## The problem
Environmental claims such as "eco-friendly" or "100% natural" are easy to make and hard to check. India's consumer protection authority issued guidelines in 2024 requiring such claims to be backed by credible evidence, but nobody reads a hundred-page sustainability report closely. This tool flags vague, absolute or unsupported claims before they are published and shows which guideline passage applies.

## Features
- **Claim detection:** a fine-tuned DistilBERT finds environmental claims in text.
- **Evidence retrieval:** sentence embeddings and FAISS search a library of guideline text, a company report and climate-science sentences.
- **Claim verification:** an NLI model checks whether retrieved evidence supports or disputes a claim.
- **Compliance flags:** wording rules (generic term, absolute claim, aspirational claim, comparison without a basis, certification without a named body, no scope), each linked to the retrieved guideline passage and page number.
- **Image analysis:** EasyOCR (pretrained) reads text on packaging, and a **MobileNetV3 classifier trained on 12,259 waste images** identifies the packaging material. A claim such as "plastic-free" is compared with the result as an observation, not as proof.
- **PDF reports:** upload a sustainability report and scan it page by page.
- **Visual results:** a risk gauge per claim, highlighted vague words and proof chips, with the explanation one click away.
- **X-ray lens:** move the cursor over a scanned image to reveal each claim's verdict.
- **Looks vs proof:** compares how green an image looks (colour and imagery, a rough heuristic) with how well its wording holds up.
- **Symbol finder (optional):** pretrained [OWL-ViT](https://huggingface.co/google/owlvit-base-patch32) (Apache 2.0) looks for leaves, trees, globes, recycling symbols and seals. A symbol is not proof.
- **Camera scan and slogan check:** scan from a webcam or phone; short lines with green wording are checked even if the claim detector would skip them.
- **One-click examples and a game:** sample claims on the Text tab and a four-round "Spot the greenwash" page.
- **Report output:** four categories (Substantiated, Contradicted by evidence, Insufficient evidence, Potentially misleading), a rule-based risk indicator from 0 to 100 with a visible breakdown, and a downloadable report. The score is **not** a probability that a claim is true.

## Architecture
```mermaid
flowchart LR
  A["Text / image / PDF"] --> B["OCR and PDF text extraction"]
  A --> M["Material classifier (MobileNetV3)"]
  B --> C["Claim detection (DistilBERT)"]
  C --> D["Claim splitting"]
  D --> E["FAISS evidence retrieval"]
  E --> F["NLI verification"]
  D --> G["Compliance rules"]
  F --> H["Category, risk indicator, report"]
  G --> H
  M --> H
```

## Results (held-out test sets)

**Claim detection and verification (macro F1)**

| Task | Model | Macro F1 |
|---|---|---:|
| Claim detection | TF-IDF + Logistic Regression | 0.80 |
| Claim detection | **DistilBERT** | **0.90** |
| Claim verification | TF-IDF + Logistic Regression | 0.47 |
| Claim verification | DistilBERT | 0.49 |
| Claim verification | **NLI DistilRoBERTa** | **0.58** |

**Packaging material classification** (1,839 test images, 10 classes, one training run of 5 epochs per model)

| Model | Accuracy | Macro F1 | Parameters | Training time | Estimated CO2e |
|---|---:|---:|---:|---:|---:|
| ResNet18 | 89.3% | 0.882 | 11.2M | 386 s | 0.00115 kg |
| **MobileNetV3-Large** | **94.0%** | **0.934** | **4.2M** | **246 s** | **0.00076 kg** |

The smaller model was both more accurate and cheaper to train, so the app uses it. Emissions are CodeCarbon estimates. Confusion matrices are in `images/` and `results/`.

## Datasets and evidence
- **Climate-FEVER** (Kaggle: bouweceunen/climate-fever-dataset) for claim verification
- **climatebert/environmental_claims** (Hugging Face) for claim detection
- **Garbage Classification v2** (Kaggle: sumn2u/garbage-classification-v2), standardized_256 version, 12,259 images, 10 classes
- **Evidence library:** India's greenwashing and green-claims advertising guidelines, Hindustan Unilever's BRSR report (FY2024-25) and Wikipedia sentences from Climate-FEVER

## Project structure
| File | Purpose |
|---|---|
| `app.py` | Streamlit app (text, image and PDF tabs, evidence viewer) |
| `engine.py` | Claim detection, evidence retrieval, verification and categories |
| `compliance.py` | Guideline-linked wording rules |
| `material.py` | Packaging material model and claim consistency check |
| `assets.py` | Downloads models and the evidence index from Hugging Face |
| `greenwashing.py` | First version of the detector |
| `vision.py` | Green-colour measure and symbol finder |
| `lens.py` | Cursor-following X-ray lens |
| `ui.py` | Gauge, chips, bars and highlighting |
| `pages/` | Label scan page (first-version detector) and the game |
| `images/`, `results/` | Evaluation figures and results |

## Run it
```bash
git clone https://github.com/tanisha-h/claim-check.git
cd claim-check
pip install -r requirements.txt
streamlit run app.py
```
On first run the app downloads its models and evidence index (about 600 MB) from Hugging Face (`tanisha-h/claim-check-assets`). Training was done in Google Colab on a T4 GPU.

## Limitations
- Verification is moderate (0.58 macro F1), so treat verdicts as hints.
- The evidence library is small and mostly general climate science, so many company claims return "Insufficient evidence".
- The risk score is a hand-written rule set and has not been validated.
- The image model was trained on waste photos, not shop packaging, and identifying a material does not show that a product is recyclable or eco-friendly.
- The claim detector was trained on formal report sentences and can miss short marketing slogans.
- Each model was trained once, so differences between models may partly be run-to-run noise.
- The full pipeline has not yet been evaluated on a hand-labelled test set.

## Important note
This is a student project. Results are produced by models and rules over a small evidence library and are not proof that any company is or is not greenwashing. They are not legal advice. Example claims used in testing come from public websites and are used only to test the tool.

## References and credits
- Diggelmann et al., CLIMATE-FEVER (arXiv 2012.00614)
- Stammbach et al., environmental claims dataset (arXiv 2209.00507)
- Kunwar, The Garbage Dataset (arXiv 2602.10500)
- ChurchillonData/claimify-esg (MIT), design inspiration for PDF ingestion and evidence retrieval; no code copied
- Central Consumer Protection Authority (India), Guidelines for Prevention and Regulation of Greenwashing or Misleading Environmental Claims, 2024
- Hugging Face Transformers, sentence-transformers, FAISS, EasyOCR, pdfplumber, PyTorch, torchvision, CodeCarbon, Streamlit
- Wikipedia text is used under CC BY-SA

## Licence
MIT for this code (see `LICENSE`). Datasets, models and documents keep their own licences.

Author: tanisha
Trained models, datasets, evidence databases and PDF source documents are not included in this public repository. They must be obtained separately before running the complete application.
