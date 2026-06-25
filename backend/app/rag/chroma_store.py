import logging
from pathlib import Path
from typing import Optional, Protocol

from app.config import get_settings

logger = logging.getLogger(__name__)

_store: Optional["PolicyStoreProtocol"] = None


class PolicyStoreProtocol(Protocol):
    def initialize_from_directory(self, directory: str) -> None: ...
    def retrieve(self, query: str, n_results: int = 4) -> list[dict]: ...
    def get_context_string(self, query: str, n_results: int = 4) -> str: ...


class ChromaPolicyStore:
    """ChromaDB persistent store — local dev: pip install chromadb."""

    COLLECTION_NAME = "refund_policies"

    def __init__(self) -> None:
        import chromadb
        from chromadb.utils import embedding_functions

        settings = get_settings()
        persist_path = Path(settings.chroma_persist_dir)
        persist_path.mkdir(parents=True, exist_ok=True)

        self._client = chromadb.PersistentClient(path=str(persist_path))
        self._embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=settings.embedding_model
        )
        self._collection = self._client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            embedding_function=self._embedding_fn,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("ChromaDB initialized at %s", persist_path.resolve())

    def initialize_from_directory(self, directory: str) -> None:
        policy_dir = Path(directory)
        if not policy_dir.exists():
            logger.warning("Policy directory not found: %s", directory)
            return

        policy_files = sorted(policy_dir.glob("*.md"))
        expected_sources = {f.name for f in policy_files}

        indexed_sources: set[str] = set()
        if self._collection.count() > 0:
            existing = self._collection.get(include=["metadatas"])
            for meta in existing.get("metadatas") or []:
                if meta and meta.get("source"):
                    indexed_sources.add(meta["source"])

        if expected_sources and expected_sources == indexed_sources:
            logger.info("ChromaDB up to date with %d policy documents", len(expected_sources))
            return

        if self._collection.count() > 0:
            logger.info("Policy files changed — re-indexing ChromaDB")
            self._client.delete_collection(self.COLLECTION_NAME)
            self._collection = self._client.get_or_create_collection(
                name=self.COLLECTION_NAME,
                embedding_function=self._embedding_fn,
                metadata={"hnsw:space": "cosine"},
            )

        documents: list[str] = []
        metadatas: list[dict] = []
        ids: list[str] = []

        for file_path in policy_files:
            content = file_path.read_text(encoding="utf-8")
            chunks = self._chunk_document(content)
            for i, chunk in enumerate(chunks):
                documents.append(chunk)
                metadatas.append({"source": file_path.name, "chunk_index": i})
                ids.append(f"{file_path.stem}_{i}")

        if documents:
            self._collection.add(documents=documents, metadatas=metadatas, ids=ids)
            logger.info("Indexed %d chunks from %d policy files in ChromaDB", len(documents), len(policy_files))

    def _chunk_document(self, content: str, chunk_size: int = 500) -> list[str]:
        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
        chunks: list[str] = []
        current = ""
        for para in paragraphs:
            if len(current) + len(para) < chunk_size:
                current = f"{current}\n\n{para}".strip()
            else:
                if current:
                    chunks.append(current)
                current = para
        if current:
            chunks.append(current)
        return chunks if chunks else [content]

    def retrieve(self, query: str, n_results: int = 4) -> list[dict]:
        if self._collection.count() == 0:
            return []
        count = min(n_results, self._collection.count())
        results = self._collection.query(query_texts=[query], n_results=count)
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]
        return [
            {"content": doc, "source": meta.get("source", "unknown"), "score": 1 - dist}
            for doc, meta, dist in zip(documents, metadatas, distances)
        ]

    def get_context_string(self, query: str, n_results: int = 4) -> str:
        results = self.retrieve(query, n_results)
        if not results:
            return "No policy documents found."
        return "\n\n---\n\n".join(f"[{r['source']}]\n{r['content']}" for r in results)


class SimplePolicyStore:
    """Fallback vector store if ChromaDB is unavailable."""

    def __init__(self) -> None:
        import pickle

        import numpy as np
        from sentence_transformers import SentenceTransformer

        settings = get_settings()
        self._persist_path = Path(settings.chroma_persist_dir) / "policy_embeddings.pkl"
        self._persist_path.parent.mkdir(parents=True, exist_ok=True)
        self._documents: list[str] = []
        self._metadatas: list[dict] = []
        self._embeddings = None
        self._model = SentenceTransformer(settings.embedding_model)
        self._np = np
        self._pickle = pickle
        self._load()

    def _load(self) -> None:
        if self._persist_path.exists():
            with open(self._persist_path, "rb") as f:
                data = self._pickle.load(f)
            self._documents = data["documents"]
            self._metadatas = data["metadatas"]
            self._embeddings = data["embeddings"]

    def _save(self) -> None:
        with open(self._persist_path, "wb") as f:
            self._pickle.dump(
                {"documents": self._documents, "metadatas": self._metadatas, "embeddings": self._embeddings},
                f,
            )

    def initialize_from_directory(self, directory: str) -> None:
        if self._documents:
            return
        policy_dir = Path(directory)
        if not policy_dir.exists():
            return
        documents, metadatas = [], []
        for file_path in sorted(policy_dir.glob("*.md")):
            content = file_path.read_text(encoding="utf-8")
            for i, chunk in enumerate(self._chunk_document(content)):
                documents.append(chunk)
                metadatas.append({"source": file_path.name, "chunk_index": i})
        if not documents:
            return
        self._embeddings = self._np.array(self._model.encode(documents, show_progress_bar=False))
        self._documents = documents
        self._metadatas = metadatas
        self._save()
        logger.info("Indexed %d policy chunks (fallback store)", len(documents))

    def _chunk_document(self, content: str, chunk_size: int = 500) -> list[str]:
        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
        chunks, current = [], ""
        for para in paragraphs:
            if len(current) + len(para) < chunk_size:
                current = f"{current}\n\n{para}".strip()
            else:
                if current:
                    chunks.append(current)
                current = para
        if current:
            chunks.append(current)
        return chunks if chunks else [content]

    def retrieve(self, query: str, n_results: int = 4) -> list[dict]:
        if not self._documents or self._embeddings is None:
            return []
        query_emb = self._model.encode([query], show_progress_bar=False)[0]
        norms = self._np.linalg.norm(self._embeddings, axis=1) * self._np.linalg.norm(query_emb)
        similarities = self._np.dot(self._embeddings, query_emb) / (norms + 1e-10)
        top_indices = self._np.argsort(similarities)[::-1][:n_results]
        return [
            {"content": self._documents[i], "source": self._metadatas[i].get("source", "unknown"), "score": float(similarities[i])}
            for i in top_indices
        ]

    def get_context_string(self, query: str, n_results: int = 4) -> str:
        results = self.retrieve(query, n_results)
        if not results:
            return "No policy documents found."
        return "\n\n---\n\n".join(f"[{r['source']}]\n{r['content']}" for r in results)


def _create_store() -> PolicyStoreProtocol:
    try:
        return ChromaPolicyStore()
    except Exception as e:
        logger.warning("ChromaDB unavailable (%s) — using fallback store. Run: pip install chromadb", e)
        return SimplePolicyStore()


def get_policy_store() -> PolicyStoreProtocol:
    global _store
    if _store is None:
        _store = _create_store()
    return _store
