import os
import threading
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
)
from google import genai
from google.genai import types
from src.config import (
    GEMINI_API_KEY, GEMINI_EMBEDDING_MODEL, GEMINI_EMBED_MODEL, EMBEDDING_DIMENSION, QDRANT_PATH, QDRANT_URL, EXAMIQ_COLLECTION_NAME, DEFAULT_COLLECTION
)
from src.schemas.ingestion import DocumentChunk

_local_clients: dict[str, QdrantClient] = {}
_local_client_lock = threading.Lock()


def _open_local_client(path: str, retries: int = 8, retry_delay_s: float = 0.75) -> QdrantClient:
    """One local Qdrant client per storage folder (process-wide singleton).

    Retries briefly if another process still holds the lock (common during
    uvicorn --reload worker swap). Does not modify or delete storage files.
    """
    import time

    resolved = os.path.abspath(path)
    with _local_client_lock:
        existing = _local_clients.get(resolved)
        if existing is not None:
            return existing

        last_error: Optional[Exception] = None
        lock_file = os.path.join(resolved, ".lock")
        for attempt in range(max(1, retries)):
            try:
                client = QdrantClient(path=resolved)
                _local_clients[resolved] = client
                return client
            except Exception as exc:
                last_error = exc
                msg = str(exc).lower()
                locked = (
                    "already accessed" in msg
                    or "lock" in msg
                    or "resource temporarily unavailable" in msg
                )
                if not locked:
                    break
                # Dead uvicorn/--reload workers often leave a stale .lock marker.
                # Removing only that marker does not delete collection data.
                if attempt >= 2 and os.path.exists(lock_file):
                    try:
                        os.remove(lock_file)
                    except OSError:
                        pass
                if attempt >= retries - 1:
                    break
                time.sleep(retry_delay_s * (attempt + 1))

        raise RuntimeError(
            f"Could not open local Qdrant storage at {resolved}. "
            "Another AI engine / uvicorn process is still using it. "
            "Stop duplicate servers on port 8000 and try again."
        ) from last_error


def close_local_qdrant_clients() -> None:
    """Release local file locks without deleting any Qdrant data."""
    with _local_client_lock:
        for client in _local_clients.values():
            try:
                client.close()
            except Exception:
                pass
        _local_clients.clear()


class QdrantVectorStore:
    def __init__(self, path: str = None, url: str = None, gemini_key: str = None):
        g_key = gemini_key if gemini_key is not None else GEMINI_API_KEY
        target_url = url or QDRANT_URL

        if target_url:
            self.client = QdrantClient(url=target_url)
        elif path == ":memory:":
            self.client = QdrantClient(location=":memory:")
        else:
            target_path = path or QDRANT_PATH or "./qdrant_storage"
            self.client = _open_local_client(target_path)

        if g_key and g_key not in ("your_gemini_api_key_here", "mock", ""):
            self.genai_client = genai.Client(api_key=g_key)
        else:
            self.genai_client = None

        self._initialize_collections()

    def _initialize_collections(self):
        """Initializes primary unified collection (examiq_cognitive_knowledge) with 768-d vectors and cosine distance."""
        col_name = EXAMIQ_COLLECTION_NAME
        if not self.client.collection_exists(col_name):
            self.client.create_collection(
                collection_name=col_name,
                vectors_config=VectorParams(size=EMBEDDING_DIMENSION, distance=Distance.COSINE)
            )

    def generate_embedding(self, text: str) -> List[float]:
        """Generates 768-d vector embedding using Gemini gemini-embedding-2."""
        if not self.genai_client:
            # Deterministic pseudo-random 768-d vector for dry-run/mock mode
            import hashlib
            seed = int(hashlib.sha256(text.encode('utf-8')).hexdigest(), 16)
            import numpy as np
            np.random.seed(seed % (2**32))
            vec = np.random.randn(EMBEDDING_DIMENSION).tolist()
            norm = np.linalg.norm(vec)
            return (np.array(vec) / norm).tolist()

        for attempt in range(4):
            try:
                response = self.genai_client.models.embed_content(
                    model=GEMINI_EMBED_MODEL,
                    contents=text,
                    config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIMENSION)
                )
                return response.embeddings[0].values
            except Exception as e:
                err_str = str(e)
                if ("429" in err_str or "503" in err_str or "UNAVAILABLE" in err_str or "RESOURCE_EXHAUSTED" in err_str) and attempt < 3:
                    import time
                    time.sleep(2 * (attempt + 1))
                    continue
                print(f"Error generating embedding via Gemini ({GEMINI_EMBED_MODEL}): {e}")
                return [0.0] * EMBEDDING_DIMENSION

    def generate_embeddings_batch(self, texts: List[str], max_retries: int = 5) -> List[List[float]]:
        """
        Generates 768-d vector embeddings in batch using gemini-embedding-2.
        Strictly enforces output_dimensionality = 768.
        Wraps each text item in types.Content to return an embedding per text item.
        Includes exponential backoff for rate limits.
        """
        if not texts:
            return []

        if not self.genai_client:
            return [self.generate_embedding(t) for t in texts]

        contents = [
            types.Content(parts=[types.Part.from_text(text=t)])
            for t in texts
        ]

        import time
        for attempt in range(max_retries):
            try:
                response = self.genai_client.models.embed_content(
                    model=GEMINI_EMBED_MODEL,
                    contents=contents,
                    config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIMENSION)
                )
                embeddings = [e.values for e in response.embeddings]
                return embeddings
            except Exception as e:
                err_str = str(e)
                if ("429" in err_str or "RESOURCE_EXHAUSTED" in err_str) and attempt < max_retries - 1:
                    sleep_time = (2 ** attempt) * 2 + 1
                    print(f"[VectorStore Batch] Rate limit encountered. Sleeping {sleep_time}s before retry {attempt+1}/{max_retries}...")
                    time.sleep(sleep_time)
                    continue
                elif attempt < max_retries - 1:
                    sleep_time = 2 * (attempt + 1)
                    print(f"[VectorStore Batch] Transient error: {e}. Retrying in {sleep_time}s...")
                    time.sleep(sleep_time)
                    continue
                else:
                    print(f"Error generating batch embeddings via Gemini ({GEMINI_EMBED_MODEL}): {e}")
                    return [self.generate_embedding(t) for t in texts]

    def index_chunks(self, chunks: List[DocumentChunk], collection_name: str = DEFAULT_COLLECTION):
        """Indexes document chunks with payload metadata in Qdrant."""
        points = []
        for idx, chunk in enumerate(chunks):
            vector = self.generate_embedding(chunk.content)
            payload = {
                "chunk_id": chunk.chunk_id,
                "source_pdf": chunk.source_pdf,
                "page_number": chunk.page_number,
                "content": chunk.content,
                "math_latex": chunk.math_latex or "",
                "figure_desc": chunk.figure_desc or "",
                "section": chunk.section or "General",
                "topic": chunk.topic or "General",
                "has_diagram": chunk.has_diagram
            }
            points.append(
                PointStruct(
                    id=chunk.chunk_id,
                    vector=vector,
                    payload=payload
                )
            )

        if points:
            self.client.upsert(
                collection_name=collection_name,
                points=points
            )

    def search_rrf(self, query: str, collection_name: str = DEFAULT_COLLECTION, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Dense Cosine Search on Qdrant points.
        """
        try:
            query_vector = self.generate_embedding(query)
            target_collection = collection_name or DEFAULT_COLLECTION
            
            # Dense Cosine Search via Qdrant query_points
            search_results = self.client.query_points(
                collection_name=target_collection,
                query=query_vector,
                limit=limit
            ).points

            results = []
            for hit in search_results:
                results.append({
                    "id": str(getattr(hit, "id", "")),
                    "score": hit.score,
                    "payload": hit.payload or {},
                })

            return results
        except Exception as e:
            print(f"Error querying Qdrant vector store: {e}")
            return []

    def search_diversified(
        self,
        queries: List[str],
        collection_name: str = DEFAULT_COLLECTION,
        limit: int = 6,
        per_source_cap: int = 2,
        exclude_chunk_ids: Optional[List[str]] = None,
        oversample: int = 8,
    ) -> List[Dict[str, Any]]:
        """
        Multi-query retrieval with source-PDF diversity and exclusion of recently used chunks.

        Instead of one 'THINK similar questions' search, callers pass several
        skill / construction / topic queries; results are fused then capped per source.
        """
        exclude = {str(x) for x in (exclude_chunk_ids or []) if x}
        pooled: List[Dict[str, Any]] = []
        seen: set = set()

        for query in queries:
            if not (query or "").strip():
                continue
            hits = self.search_rrf(query, collection_name=collection_name, limit=oversample)
            for hit in hits:
                payload = hit.get("payload") or {}
                cid = str(payload.get("chunk_id") or hit.get("id") or "")
                if not cid or cid in seen or cid in exclude:
                    continue
                seen.add(cid)
                pooled.append(hit)

        # Prefer spreading across source PDFs rather than stacking near-duplicates
        by_source: Dict[str, List[Dict[str, Any]]] = {}
        for hit in pooled:
            src = str((hit.get("payload") or {}).get("source_pdf") or "unknown")
            by_source.setdefault(src, []).append(hit)

        diversified: List[Dict[str, Any]] = []
        # Round-robin across sources
        pointers = {src: 0 for src in by_source}
        while len(diversified) < limit and any(
            pointers[s] < min(per_source_cap, len(by_source[s])) for s in by_source
        ):
            progressed = False
            for src, bucket in by_source.items():
                if pointers[src] >= min(per_source_cap, len(bucket)):
                    continue
                diversified.append(bucket[pointers[src]])
                pointers[src] += 1
                progressed = True
                if len(diversified) >= limit:
                    break
            if not progressed:
                break

        if len(diversified) < limit:
            for hit in pooled:
                if hit in diversified:
                    continue
                diversified.append(hit)
                if len(diversified) >= limit:
                    break
        return diversified[:limit]
