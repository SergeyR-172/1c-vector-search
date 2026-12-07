import os
import atexit
from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient


class VectorSearchEngine:
    def __init__(self):
        self.storage_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qdrant_storage")
        self.collection_name = "onec_forum_archive"
        self.qdrant_client = None
        self.sentence_model = None

        atexit.register(self.close)
        self._init_qdrant()

    def close(self):
        if self.qdrant_client is not None:
            try:
                self.qdrant_client.close()
            except Exception:
                pass

    def _init_qdrant(self):
        model_name = "cointegrated/rubert-tiny2"
        try:
            self.sentence_model = SentenceTransformer(model_name, local_files_only=True)
        except Exception:
            self.sentence_model = SentenceTransformer(model_name)

        self.qdrant_client = QdrantClient(path=self.storage_path)
        info = self.qdrant_client.get_collection(self.collection_name)
        print(f"Векторная база Qdrant загружена из '{self.storage_path}' ({info.points_count} векторов).")

    def search(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        clean_query = (query or "").strip()
        if not clean_query:
            records, _ = self.qdrant_client.scroll(
                collection_name=self.collection_name,
                limit=top_k,
                with_payload=True,
            )
            return [{**r.payload, "score": 1.0} for r in records]

        q_vec = self.sentence_model.encode(clean_query).tolist()
        q_res = self.qdrant_client.query_points(
            collection_name=self.collection_name,
            query=q_vec,
            using="prompt",
            limit=top_k,
            with_payload=True,
        )
        hits = []
        for hit in q_res.points:
            item = dict(hit.payload)
            sc = float(hit.score)
            item["score"] = round(max(0.0, min(1.0, (sc + 1.0) / 2.0 if sc < 0 else sc)), 4)
            hits.append(item)
        return hits
