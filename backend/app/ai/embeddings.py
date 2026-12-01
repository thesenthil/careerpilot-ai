"""Local 384-dim semantic embeddings (Sentence Transformers with offline deterministic fallback)."""

from __future__ import annotations

import hashlib
import math
import os
import re
from pathlib import Path
from typing import Any

from app.core.config import Settings

EMBEDDING_DIM = 384
_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9+#.-]{1,30}")
_MODEL_CACHE: dict[str, Any] = {}


def deterministic_hash_embedding(text: str) -> list[float]:
    """Build an L2-normalized 384-dim hashed unigram+bigram vector (offline/CI-safe)."""
    vec = [0.0] * EMBEDDING_DIM
    tokens = _TOKEN_RE.findall(text.lower())
    if not tokens:
        return vec
    grams = list(tokens) + [f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1)]
    for gram in grams:
        digest = hashlib.blake2b(gram.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % EMBEDDING_DIM
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        weight = 1.4 if "_" not in gram else 0.9
        vec[idx] += sign * weight
    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [round(v / norm, 6) for v in vec]
    return vec


def cosine_similarity(vec_a: list[float] | None, vec_b: list[float] | None) -> float:
    """Return bounded [0.0, 1.0] cosine similarity between two 384-dim vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b, strict=False))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a <= 0 or norm_b <= 0:
        return 0.0
    raw = dot / (norm_a * norm_b)
    return max(0.0, min(1.0, round(raw, 4)))


class EmbeddingService:
    """Computes local 384-dim embeddings via SentenceTransformers or hashed fallback."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _load_sentence_transformer(self) -> Any | None:
        if not self._settings.enable_local_embeddings or self._settings.app_env == "test":
            return None
        model_name = self._settings.embedding_model_name
        if model_name in _MODEL_CACHE:
            return _MODEL_CACHE[model_name]
        try:
            cache_dir = Path(self._settings.embedding_cache_dir).resolve()
            cache_dir.mkdir(parents=True, exist_ok=True)
            os.environ.setdefault("HF_HOME", str(cache_dir))
            from sentence_transformers import SentenceTransformer

            model = SentenceTransformer(model_name, cache_folder=str(cache_dir), device="cpu")
            _MODEL_CACHE[model_name] = model
            return model
        except Exception:
            return None

    def embed_text(self, text: str, *, force_local_model: bool = False) -> tuple[list[float], str]:
        """Return (384-dim normalized vector, model_label)."""
        clean = " ".join(text.split())[:6000]
        if force_local_model:
            cache_dir = Path(self._settings.embedding_cache_dir).resolve()
            cache_dir.mkdir(parents=True, exist_ok=True)
            os.environ.setdefault("HF_HOME", str(cache_dir))
            from sentence_transformers import SentenceTransformer

            model_name = self._settings.embedding_model_name
            model = _MODEL_CACHE.get(model_name) or SentenceTransformer(
                model_name, cache_folder=str(cache_dir), device="cpu"
            )
            _MODEL_CACHE[model_name] = model
            raw_vec = model.encode(clean, normalize_embeddings=True)
            return [round(float(x), 6) for x in raw_vec.tolist()], model_name

        st_model = self._load_sentence_transformer()
        if st_model is not None:
            try:
                raw_vec = st_model.encode(clean, normalize_embeddings=True)
                return [round(float(x), 6) for x in raw_vec.tolist()], (
                    self._settings.embedding_model_name
                )
            except Exception:
                pass
        return deterministic_hash_embedding(clean), "deterministic-hash-384"
