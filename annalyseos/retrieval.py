"""Grounded retrieval for Keystone.

Combines IST 2563 Module 14 Demo 5 (TF-IDF + cosine similarity retrieval with a
"too low, I don't know" threshold) with the MAIN LLM Wiki / RAG labs.
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .profile import KNOWLEDGE_CHUNKS


class Retriever:
    def __init__(self, chunks=KNOWLEDGE_CHUNKS, threshold: float = 0.08):
        self.chunks = list(chunks)
        self.threshold = threshold
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        self.matrix = self.vectorizer.fit_transform(self.chunks)

    def search(self, question: str, k: int = 3):
        """Return [(chunk, score)] above the threshold, best first. Empty list = 'I don't know'."""
        sims = cosine_similarity(self.vectorizer.transform([question]), self.matrix)[0]
        ranked = sims.argsort()[::-1][:k]
        return [(self.chunks[i], float(sims[i])) for i in ranked if sims[i] >= self.threshold]
