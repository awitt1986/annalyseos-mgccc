"""Grounded retrieval for Keystone.

Combines IST 2563 Module 14 Demo 5 (TF-IDF + cosine similarity retrieval with a
"too low, I don't know" threshold) with the MAIN LLM Wiki / RAG labs.
"""
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .profile import KNOWLEDGE_CHUNKS


class Retriever:
    def __init__(self, chunks=KNOWLEDGE_CHUNKS, threshold: float = 0.08):
        self.chunks = list(chunks)
        self.threshold = threshold
        # The builder's name is in almost every chunk, so it is ignored when matching;
        # otherwise any question that names her would clear the threshold.
        stop_words = list(ENGLISH_STOP_WORDS | {"annalyse", "crane"})
        self.vectorizer = TfidfVectorizer(stop_words=stop_words, ngram_range=(1, 2))
        self.matrix = self.vectorizer.fit_transform(self.chunks)

    def search(self, question: str, k: int = 3):
        """Return [(chunk, score)] above the threshold, best first. Empty list = 'I don't know'."""
        sims = cosine_similarity(self.vectorizer.transform([question]), self.matrix)[0]
        ranked = sims.argsort()[::-1][:k]
        return [(self.chunks[i], float(sims[i])) for i in ranked if sims[i] >= self.threshold]
