# Greenwashing Detection in ESG Reports

## Project Overview
A project that uses machine learning and NLP techniques to analyse environmental claims and support greenwashing detection.

## Technologies Used
- Python
- Streamlit
- PyTorch
- Transformers
- Sentence Transformers
- FAISS
- Scikit-learn
- EasyOCR
- PDFPlumber

## Material Classification Results

| Model | Test Accuracy | Macro F1 |
|---|---:|---:|
| ResNet18 | 89.34% | 88.21% |
| MobileNetV3 Large | 94.02% | 93.35% |

## Project Structure
- app.py - Streamlit application
- engine.py - Claim verification and evidence retrieval
- compliance.py - Compliance processing
- material.py - Material classification
- greenwashing.py - Greenwashing analysis
- pages/ - Additional application pages
- images/ - Evaluation images
- results/ - Evaluation results

## Installation
Clone the repository:

```bash
git clone https://github.com/tanisha-h/claim-check.git
cd claim-check
pip install -r requirements.txt
```

## Important Note
Trained models, datasets, evidence databases and PDF source documents are not included in this public repository. They must be obtained separately before running the complete application.
