import os
import uuid
from typing import List, Dict, Any, Optional
from app.config import settings

class VectorStore:
    def __init__(self):
        self._client = None
        self._collection = None
        self._embedding_function = None

    def _init_chroma(self):
        if self._client is not None:
            return
            
        import chromadb
        from chromadb.config import Settings as ChromaSettings
        from chromadb.utils import embedding_functions

        self._client = chromadb.PersistentClient(
            path=settings.CHROMA_DIR,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        
        # Use SentenceTransformers all-MiniLM-L6-v2
        try:
            self._embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name=settings.EMBEDDING_MODEL
            )
        except Exception as e:
            print(f"Warning: SentenceTransformer init failed ({e}), using default embedding function")
            self._embedding_function = embedding_functions.DefaultEmbeddingFunction()

        self._collection = self._client.get_or_create_collection(
            name="gapfinder_documents",
            embedding_function=self._embedding_function,
            metadata={"hnsw:space": "cosine"}
        )

    def delete_document_chunks(self, user_id: int, filename: str):
        """
        Removes any previous chunks for this user and filename to prevent duplicate entries.
        """
        self._init_chroma()
        try:
            matching = self._collection.get(where={"user_id": int(user_id)})
            if matching and "ids" in matching and matching["ids"]:
                ids_to_del = [
                    id_ for id_, meta in zip(matching["ids"], matching["metadatas"])
                    if meta.get("filename") == filename
                ]
                if ids_to_del:
                    self._collection.delete(ids=ids_to_del)
        except Exception as e:
            print(f"Notice: delete_document_chunks for {filename}: {e}")

    def add_chunks(self, user_id: int, filename: str, category: str, chunks: List[Dict[str, Any]]) -> int:
        """
        Stores chunks in ChromaDB with metadata: user_id, filename, category, page, section.
        Deletes old chunks for the same filename & user first to avoid duplication.
        """
        self._init_chroma()
        if not chunks:
            return 0
            
        # Clean previous chunks of this file if re-uploaded
        self.delete_document_chunks(user_id=user_id, filename=filename)
            
        ids = []
        documents = []
        metadatas = []
        
        for i, chunk in enumerate(chunks):
            chunk_id = f"user_{user_id}_{filename}_{i}_{uuid.uuid4().hex[:8]}"
            ids.append(chunk_id)
            documents.append(chunk["text"])
            metadatas.append({
                "user_id": int(user_id),
                "filename": str(filename),
                "category": str(category),
                "page": int(chunk.get("page", 1)),
                "section": str(chunk.get("section", "General"))
            })
            
        self._collection.add(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )
        return len(ids)

    def query_study_materials(self, user_id: int, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
        """
        STRICT RAG RETRIEVAL:
        Retrieves ONLY chunks belonging to the current user and category == 'Study Material'.
        """
        self._init_chroma()
        
        # Strict user and category isolation filter
        where_filter = {
            "$and": [
                {"user_id": {"$eq": int(user_id)}},
                {"category": {"$eq": "Study Material"}}
            ]
        }
        
        results = self._collection.query(
            query_texts=[query],
            n_results=top_k,
            where=where_filter
        )
        
        retrieved_chunks = []
        if results and "documents" in results and results["documents"]:
            docs = results["documents"][0]
            metas = results["metadatas"][0] if "metadatas" in results else []
            dists = results["distances"][0] if "distances" in results and results["distances"] else [0.0]*len(docs)
            
            for doc_text, meta, dist in zip(docs, metas, dists):
                retrieved_chunks.append({
                    "text": doc_text,
                    "filename": meta.get("filename", "Unknown"),
                    "page": meta.get("page", 1),
                    "section": meta.get("section", "General"),
                    "category": meta.get("category", "Study Material"),
                    "distance": dist
                })
                
        return retrieved_chunks

    def query_all_by_category(self, user_id: int, category: str, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Retrieves chunks filtered by user_id and category (e.g., 'Syllabus' or 'Past Papers').
        """
        self._init_chroma()
        where_filter = {
            "$and": [
                {"user_id": {"$eq": int(user_id)}},
                {"category": {"$eq": category}}
            ]
        }
        results = self._collection.query(
            query_texts=[query],
            n_results=top_k,
            where=where_filter
        )
        retrieved_chunks = []
        if results and "documents" in results and results["documents"]:
            docs = results["documents"][0]
            metas = results["metadatas"][0] if "metadatas" in results else []
            for doc_text, meta in zip(docs, metas):
                retrieved_chunks.append({
                    "text": doc_text,
                    "filename": meta.get("filename", "Unknown"),
                    "page": meta.get("page", 1),
                    "section": meta.get("section", "General")
                })
        return retrieved_chunks

vector_store = VectorStore()
