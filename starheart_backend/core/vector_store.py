# core/vector_store.py
import os
import chromadb

chroma_client = chromadb.PersistentClient(path="./vector_db")

long_term_collection = chroma_client.get_or_create_collection("long_term")
mid_term_collection = chroma_client.get_or_create_collection("mid_term")

class VectorStore:
    @staticmethod
    def search(query: str, k: int = 3, type: str = "long_term"):
        collection = long_term_collection if type == "long_term" else mid_term_collection
        res = collection.query(query_texts=[query], n_results=k)
        return res.get("documents", [[]])[0]

    @staticmethod
    def add(text: str, type: str = "long_term"):
        collection = long_term_collection if type == "long_term" else mid_term_collection
        collection.add(documents=[text], ids=[f"doc_{hash(text)}"])