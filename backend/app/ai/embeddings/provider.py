import hashlib
import re
from abc import ABC, abstractmethod
from functools import lru_cache

import httpx
import numpy as np

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

TOKEN_RE = re.compile(r"[a-zA-Z0-9_-]{2,}")


class EmbeddingProvider(ABC):
    @abstractmethod
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    @abstractmethod
    def embed_query(self, text: str) -> list[float]: ...


class DeterministicIndustrialEmbedder(EmbeddingProvider):
    """
    Lightweight, deterministic 384-dim feature-hashed token + character trigram embedder.
    Enables fast semantic cosine similarity in ChromaDB offline/CI without a 2GB PyTorch download.
    """

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim

    def _embed_one(self, text: str) -> list[float]:
        vec = np.zeros(self.dim, dtype=np.float32)
        lowered = text.lower()
        tokens = TOKEN_RE.findall(lowered)
        for tok in tokens:
            h = int.from_bytes(hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest(), "little")
            idx = h % self.dim
            sign = 1.0 if ((h >> 16) & 1) == 0 else -1.0
            vec[idx] += sign * 2.0
            # Add character 3-grams for morphological similarity
            if len(tok) >= 4:
                for i in range(len(tok) - 2):
                    gram = tok[i : i + 3]
                    gh = int.from_bytes(
                        hashlib.blake2b(gram.encode("utf-8"), digest_size=4).digest(), "little"
                    )
                    vec[gh % self.dim] += 0.35 if (gh & 1) == 0 else -0.35

        norm = float(np.linalg.norm(vec))
        if norm > 1e-8:
            vec /= norm
        else:
            vec[0] = 1.0
        return vec.tolist()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed_one(text)


class SentenceTransformerEmbedder(EmbeddingProvider):
    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        embeddings = self._model.encode(texts, normalize_embeddings=True)
        return [e.tolist() for e in embeddings]

    def embed_query(self, text: str) -> list[float]:
        embedding = self._model.encode([text], normalize_embeddings=True)[0]
        return embedding.tolist()


class OllamaEmbedder(EmbeddingProvider):
    def __init__(self, base_url: str, model_name: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name

    def _embed_one(self, text: str) -> list[float]:
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(
                f"{self.base_url}/api/embeddings",
                json={"model": self.model_name, "prompt": text},
            )
            resp.raise_for_status()
            return resp.json()["embedding"]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed_one(text)


@lru_cache
def get_embedding_provider() -> EmbeddingProvider:
    settings = get_settings()
    provider = settings.embedding_provider
    if provider == "sentence_transformers":
        try:
            return SentenceTransformerEmbedder(settings.embedding_model)
        except ImportError:
            logger.warning("sentence_transformers_missing_falling_back_to_deterministic")
    elif provider == "ollama":
        return OllamaEmbedder(settings.ollama_base_url, settings.embedding_model)
    return DeterministicIndustrialEmbedder()
