"""
Semantic similarity module with lazy-loaded sentence-transformers (all-MiniLM-L6-v2)
and SHA-256 embedding caching. Falls back cleanly to scikit-learn TF-IDF cosine similarity
when sentence-transformers is not installed or model loading fails.
"""

import hashlib
import logging
import threading
from typing import Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class SimilarityEngine:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model = None
        self._model_attempted = False
        self._backend_name: str = "tfidf-cosine-fallback"
        self._embedding_cache: dict[str, np.ndarray] = {}

    def _try_load_model(self) -> None:
        if self._model_attempted:
            return
        with self._lock:
            if self._model_attempted:
                return
            self._model_attempted = True
            settings = get_settings()
            if not settings.USE_SENTENCE_TRANSFORMERS:
                self._backend_name = "tfidf-cosine-fallback"
                logger.info("Sentence transformers disabled by config; using TF-IDF cosine similarity.")
                return
            try:
                from sentence_transformers import SentenceTransformer

                model_name = settings.EMBEDDING_MODEL
                self._model = SentenceTransformer(model_name)
                self._backend_name = f"sentence-transformers:{model_name}"
                logger.info("Loaded embedding model: %s", self._backend_name)
            except Exception as exc:
                self._model = None
                self._backend_name = "tfidf-cosine-fallback"
                logger.info(
                    "Falling back to TF-IDF cosine similarity (embedding model unavailable: %s).",
                    exc.__class__.__name__,
                )

    @property
    def backend_name(self) -> str:
        # Report current state without forcing a slow download during simple health checks
        if self._model is not None:
            return self._backend_name
        if self._model_attempted:
            return self._backend_name
        settings = get_settings()
        if not settings.USE_SENTENCE_TRANSFORMERS:
            return "tfidf-cosine-fallback"
        try:
            import importlib.util

            if importlib.util.find_spec("sentence_transformers") is None:
                return "tfidf-cosine-fallback"
            return f"sentence-transformers:{settings.EMBEDDING_MODEL} (lazy)"
        except Exception:
            return "tfidf-cosine-fallback"

    def _encode_cached(self, text: str) -> Optional[np.ndarray]:
        if self._model is None:
            return None
        key = hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()
        with self._lock:
            cached = self._embedding_cache.get(key)
        if cached is not None:
            return cached
        vec = self._model.encode(text, normalize_embeddings=True)
        vec_np = np.asarray(vec, dtype=np.float32)
        with self._lock:
            if len(self._embedding_cache) > 512:
                self._embedding_cache.clear()
            self._embedding_cache[key] = vec_np
        return vec_np

    def compute_similarity(self, text_a: str, text_b: str) -> tuple[float, str]:
        """
        Return (cosine_similarity in [0.0, 1.0], backend_used).
        """
        if not text_a or not text_b or not text_a.strip() or not text_b.strip():
            return 0.0, self.backend_name

        self._try_load_model()

        if self._model is not None:
            try:
                emb_a = self._encode_cached(text_a[:4000])
                emb_b = self._encode_cached(text_b[:4000])
                if emb_a is not None and emb_b is not None:
                    score = float(np.dot(emb_a, emb_b))
                    return max(0.0, min(1.0, score)), self._backend_name
            except Exception as exc:
                logger.warning("Embedding encode failed, using TF-IDF fallback: %s", exc)

        return self._tfidf_cosine(text_a, text_b), "tfidf-cosine-fallback"

    @staticmethod
    def _tfidf_cosine(text_a: str, text_b: str) -> float:
        try:
            vectorizer = TfidfVectorizer(
                stop_words="english",
                ngram_range=(1, 2),
                sublinear_tf=True,
                max_features=5000,
            )
            matrix = vectorizer.fit_transform([text_a, text_b])
            sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
            return max(0.0, min(1.0, sim))
        except ValueError:
            return 0.0


similarity_engine = SimilarityEngine()
