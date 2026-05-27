# backend/nlp/bert_extractor.py
# Purpose: BERT NER extractor with spaCy fallback
# Author: ArchVastu Team | Date: 2026-05-27

"""Production NLP using fine-tuned BERT NER when model weights are available."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from models.schemas import ExtractedConstraints
from nlp.intent_extractor import extract_constraints as spacy_fallback

logger = logging.getLogger("archvastu.nlp.bert")

try:
    import torch
    from transformers import BertForTokenClassification, BertTokenizerFast
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

LABELS = [
    "O", "B-ROOM_TYPE", "I-ROOM_TYPE", "B-ROOM_COUNT", "I-ROOM_COUNT",
    "B-AREA_VALUE", "I-AREA_VALUE", "B-AREA_UNIT", "I-AREA_UNIT",
    "B-DIRECTION", "I-DIRECTION", "B-STYLE", "I-STYLE",
    "B-ADJACENCY", "I-ADJACENCY", "B-CONSTRAINT", "I-CONSTRAINT",
]
ID2LABEL = {i: l for i, l in enumerate(LABELS)}


class BERTExtractor:
    """
    Production NLP extractor using fine-tuned BERT NER model.
    Falls back to spaCy rule-based extractor if model not found.
    """

    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize BERT extractor.

        Args:
            model_path: Path to saved model directory
        """
        self.model_path = Path(
            model_path or os.getenv("BERT_MODEL_PATH", "ml_training/saved_models/bert_ner_finetuned")
        )
        self.model = None
        self.tokenizer = None
        self.device = "cpu"
        self._use_bert = False

        if TRANSFORMERS_AVAILABLE and self.model_path.exists():
            try:
                self.tokenizer = BertTokenizerFast.from_pretrained(str(self.model_path))
                self.model = BertForTokenClassification.from_pretrained(str(self.model_path))
                self.device = "cuda" if torch.cuda.is_available() else "cpu"
                self.model.to(self.device)
                self.model.eval()
                self._use_bert = True
                logger.info("BERT NER model loaded from %s", self.model_path)
            except Exception as exc:
                logger.warning("BERT load failed: %s — using spaCy fallback", exc)
        else:
            logger.info("BERT model not found at %s — using spaCy fallback", self.model_path)

    def extract(self, text: str) -> ExtractedConstraints:
        """
        Extract constraints using BERT or spaCy fallback.

        Args:
            text: User input text

        Returns:
            ExtractedConstraints
        """
        if not self._use_bert:
            return spacy_fallback(text)

        try:
            entities = self._run_inference(text)
            mapped = self._map_entities_to_constraints(entities)
            result = spacy_fallback(text)
            for key, val in mapped.items():
                if val is not None and hasattr(result, key):
                    setattr(result, key, val)
            if result.confidence_score < 0.6:
                result.validation_warnings.append(
                    "BERT confidence below threshold; verify extracted fields."
                )
            return result
        except Exception as exc:
            logger.error("BERT inference error: %s", exc)
            return spacy_fallback(text)

    def _run_inference(self, text: str) -> List[Dict[str, Any]]:
        """Run token classification inference."""
        assert self.tokenizer and self.model
        encoding = self.tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            max_length=128,
            return_offsets_mapping=True,
        )
        offsets = encoding.pop("offset_mapping")[0].tolist()
        input_ids = encoding["input_ids"].to(self.device)
        attention_mask = encoding["attention_mask"].to(self.device)

        with torch.no_grad():
            outputs = self.model(input_ids=input_ids, attention_mask=attention_mask)
            preds = torch.argmax(outputs.logits, dim=-1)[0].cpu().tolist()

        tokens = self.tokenizer.convert_ids_to_tokens(input_ids[0].cpu().tolist())
        return self._aggregate_subword_predictions(tokens, preds, offsets)

    def _aggregate_subword_predictions(
        self,
        tokens: List[str],
        predictions: List[int],
        offsets: List[List[int]],
    ) -> List[Dict[str, Any]]:
        """Aggregate BIO tags from subword tokens to word-level entities."""
        entities: List[Dict[str, Any]] = []
        current_label = None
        current_text: List[str] = []

        for tok, pred_id, (start, end) in zip(tokens, predictions, offsets):
            if start == end == 0:
                continue
            label = ID2LABEL.get(pred_id, "O")
            if label.startswith("B-"):
                if current_label and current_text:
                    entities.append({"label": current_label, "text": "".join(current_text).strip()})
                current_label = label[2:]
                current_text = [tok.replace("##", "")]
            elif label.startswith("I-") and current_label == label[2:]:
                current_text.append(tok.replace("##", ""))
            else:
                if current_label and current_text:
                    entities.append({"label": current_label, "text": "".join(current_text).strip()})
                current_label = None
                current_text = []

        if current_label and current_text:
            entities.append({"label": current_label, "text": "".join(current_text).strip()})
        return entities

    def _map_entities_to_constraints(self, entities: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Map NER entities to constraint fields."""
        mapped: Dict[str, Any] = {}
        for ent in entities:
            label = ent["label"]
            val = ent["text"]
            if label == "ROOM_COUNT":
                try:
                    mapped["bedrooms"] = int(val)
                except ValueError:
                    pass
            elif label == "AREA_VALUE":
                try:
                    mapped["total_area_sqft"] = float(val)
                except ValueError:
                    pass
            elif label == "DIRECTION":
                mapped["orientation"] = val.lower().replace("-facing", "")
            elif label == "STYLE":
                mapped["style"] = val.lower()
            elif label == "ROOM_TYPE":
                if "pooja" in val or "puja" in val:
                    mapped["pooja_room"] = True
                if "balcony" in val:
                    mapped["balcony"] = True
        return mapped
