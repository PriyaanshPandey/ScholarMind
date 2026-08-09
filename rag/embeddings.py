import os
from typing import List

import ollama


class EmbeddingsManager:
    """Manages embedding generation for text chunks via Ollama."""

    def __init__(self, model_name: str = "nomic-embed-text"):
        self.model_name = model_name
        host = os.getenv("OLLAMA_HOST", "http://172.17.0.1:11434")
        self.client = ollama.Client(host=host)

    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        embeddings: List[List[float]] = []
        for text in texts:
            resp = self.client.embeddings(model=self.model_name, prompt=text)
            embeddings.append(resp["embedding"])
        return embeddings

    def get_query_embedding(self, query: str) -> List[float]:
        return self.get_embeddings([query])[0]
