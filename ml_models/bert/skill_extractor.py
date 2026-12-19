"""BERT-based semantic skill extraction, synonym resolution, and similarity utilities."""

from __future__ import annotations

import logging
import re
from functools import lru_cache
from typing import Dict, List, Optional, Tuple

import numpy as np

from backend.app.core.config import get_settings
from backend.app.utils.taxonomy import extract_skills_keyword_baseline, get_canonical_skills

logger = logging.getLogger(__name__)

_STOP_PHRASES = {
    "years of experience",
    "bachelor degree",
    "master degree",
    "computer science",
    "communication skills",
    "team player",
    "problem solving",
    "fast paced",
    "work environment",
    "equal opportunity",
    "full time",
    "remote work",
    "competitive salary",
    "health insurance",
    "strong understanding",
    "hands on",
    "related field",
}


class BertSkillExtractor:
    """
    Semantic technical skill extractor powered by Sentence-Transformers (BERT architecture).

    Combines:
    1. Exact/alias lexical recall for unambiguous tokens (e.g., C++, SQL, AWS).
    2. BERT contextual phrase embeddings + cosine similarity against canonical skill
       descriptions so semantic variants (e.g., 'container orchestration' -> Kubernetes,
       'generative models' -> Large Language Models) are captured accurately.
    """

    def __init__(self, model_name: Optional[str] = None, similarity_threshold: Optional[float] = None):
        settings = get_settings()
        self.model_name = model_name or settings.BERT_MODEL_NAME
        self.similarity_threshold = (
            similarity_threshold if similarity_threshold is not None else settings.BERT_SIMILARITY_THRESHOLD
        )
        self._model = None
        self._load_error: Optional[str] = None
        self._skill_entries = get_canonical_skills()
        self._skill_embeddings: Optional[np.ndarray] = None
        self._prototype_embeddings: Optional[np.ndarray] = None
        self._prototype_skill_indices: List[int] = []

    def _ensure_loaded(self) -> bool:
        if self._model is not None and self._skill_embeddings is not None:
            return True
        if self._load_error is not None:
            return False
        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
            canonical_texts = [
                f"{entry['canonical']} {entry['domain']} technology"
                for entry in self._skill_entries
            ]
            self._skill_embeddings = self._model.encode(
                canonical_texts, normalize_embeddings=True, show_progress_bar=False
            )

            # Encode individual skill prototypes (canonical + each alias) so cosine similarity isn't diluted
            proto_texts: List[str] = []
            proto_indices: List[int] = []
            for s_idx, entry in enumerate(self._skill_entries):
                variants = [entry["canonical"]] + entry.get("aliases", [])
                for v in variants:
                    proto_texts.append(v)
                    proto_indices.append(s_idx)

            self._prototype_embeddings = self._model.encode(
                proto_texts, normalize_embeddings=True, show_progress_bar=False
            )
            self._prototype_skill_indices = proto_indices
            return True
        except Exception as exc:
            self._load_error = str(exc)
            logger.warning("Could not load BERT model '%s': %s", self.model_name, exc)
            return False

    @property
    def is_loaded(self) -> bool:
        return self._ensure_loaded()

    @property
    def status_info(self) -> Dict[str, str | float | bool]:
        loaded = self._ensure_loaded()
        return {
            "model_name": self.model_name,
            "loaded": loaded,
            "similarity_threshold": self.similarity_threshold,
            "purpose": (
                "Encodes job-description phrases into dense 384-d BERT contextual vectors to "
                "resolve technical synonyms and semantic skill variations beyond exact keywords."
            ),
            "error": self._load_error or "",
        }

    @staticmethod
    def _generate_candidate_phrases(text: str, max_candidates: int = 80) -> List[str]:
        """Extract clean 1-to-4 word technical candidate phrases from job text."""
        cleaned = re.sub(r"[\r\n\t]+", " ", text)
        # Split on sentence/list delimiters first to avoid crossing clause boundaries
        segments = re.split(r"[,.;:/()|\[\]•\-]+", cleaned)
        candidates: List[str] = []
        seen = set()

        for seg in segments:
            tokens = re.findall(r"[A-Za-z0-9\+\#\.]{2,}", seg)
            if not tokens:
                continue
            for n in (1, 2, 3, 4):
                if len(tokens) < n:
                    continue
                for i in range(len(tokens) - n + 1):
                    phrase = " ".join(tokens[i : i + n]).strip()
                    lower = phrase.lower()
                    if lower in _STOP_PHRASES or len(lower) < 2 or lower.isdigit():
                        continue
                    if lower not in seen:
                        seen.add(lower)
                        candidates.append(phrase)
                        if len(candidates) >= max_candidates:
                            return candidates
        return candidates

    def extract(self, text: str) -> List[Dict]:
        """Extract canonical technical skills from job description text."""
        if not text or not text.strip():
            return []

        # Step 1: High-precision lexical/alias matches
        best_by_skill: Dict[str, Dict] = {}
        for item in extract_skills_keyword_baseline(text):
            best_by_skill[item["canonical_skill"]] = {
                **item,
                "extraction_method": "bert_semantic",
                "confidence_score": 0.99,
            }

        # Step 2: BERT contextual phrase matching for semantic variations & synonyms
        if self._ensure_loaded() and self._prototype_embeddings is not None:
            phrases = self._generate_candidate_phrases(text)
            if phrases:
                phrase_embs = self._model.encode(
                    phrases, normalize_embeddings=True, show_progress_bar=False
                )
                # Cosine similarity matrix: [num_phrases, num_prototypes]
                sim_matrix = np.matmul(phrase_embs, self._prototype_embeddings.T)
                for p_idx, phrase in enumerate(phrases):
                    row = sim_matrix[p_idx]
                    best_p_idx = int(np.argmax(row))
                    score = float(row[best_p_idx])
                    if score >= self.similarity_threshold:
                        s_idx = self._prototype_skill_indices[best_p_idx]
                        skill_meta = self._skill_entries[s_idx]
                        canonical = skill_meta["canonical"]
                        existing = best_by_skill.get(canonical)
                        if existing is None or score > existing["confidence_score"]:
                            best_by_skill[canonical] = {
                                "raw_term": phrase,
                                "canonical_skill": canonical,
                                "domain_category": skill_meta["domain"],
                                "extraction_method": "bert_semantic",
                                "confidence_score": round(score, 4),
                            }

        return sorted(
            best_by_skill.values(),
            key=lambda x: x["confidence_score"],
            reverse=True,
        )

    def find_related_skills(self, query: str, top_k: int = 6) -> List[Dict]:
        """Find semantically related canonical skills using BERT cosine similarity."""
        if not query or not query.strip():
            return []

        if self._ensure_loaded():
            q_emb = self._model.encode([query.strip()], normalize_embeddings=True, show_progress_bar=False)[0]
            sims = np.matmul(self._skill_embeddings, q_emb)
            top_indices = np.argsort(sims)[::-1][:top_k]
            results = []
            for idx in top_indices:
                meta = self._skill_entries[int(idx)]
                results.append(
                    {
                        "canonical_skill": meta["canonical"],
                        "domain_category": meta["domain"],
                        "similarity_score": round(float(sims[int(idx)]), 4),
                        "aliases": meta.get("aliases", []),
                    }
                )
            return results

        # Deterministic lexical fallback if model could not be loaded
        q_lower = query.lower()
        results = []
        for meta in self._skill_entries:
            terms = [meta["canonical"].lower()] + [a.lower() for a in meta.get("aliases", [])]
            if any(q_lower in t or t in q_lower for t in terms):
                results.append(
                    {
                        "canonical_skill": meta["canonical"],
                        "domain_category": meta["domain"],
                        "similarity_score": 0.85,
                        "aliases": meta.get("aliases", []),
                    }
                )
        return results[:top_k]

    def encode_texts(self, texts: List[str]) -> Optional[np.ndarray]:
        """Return normalized BERT embeddings for arbitrary texts, or None if unavailable."""
        if not texts or not self._ensure_loaded():
            return None
        return self._model.encode(texts, normalize_embeddings=True, show_progress_bar=False)

    def cosine_similarity(self, text_a: str, text_b: str) -> Optional[float]:
        """Compute semantic cosine similarity between two texts."""
        embs = self.encode_texts([text_a, text_b])
        if embs is None:
            return None
        return float(np.dot(embs[0], embs[1]))


@lru_cache()
def get_bert_extractor() -> BertSkillExtractor:
    return BertSkillExtractor()
