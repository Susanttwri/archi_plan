# HouseGAN++ Model Weights

The HouseGAN++ fine-tuned weights are not included in this repository due to size (~500MB).

## Download Instructions

1. Train using `ml_training/scripts/train_housegan.py` on Google Colab with GPU
2. Or download pre-trained weights from your team's Google Drive
3. Place the file at: `ml_training/saved_models/housegan_finetuned.pth`

## BERT NER Model

Fine-tuned BERT weights should be placed at:
`ml_training/saved_models/bert_ner_finetuned/`

Train using: `python ml_training/scripts/train_bert_ner.py`

## Fallback Mode

Without these weights, ArchVastu AI automatically uses:
- **spaCy rule-based NLP** (no GPU required)
- **SVG floor plan generator** (pure Python, always works)

The application is fully functional in demo mode without ML weights.
