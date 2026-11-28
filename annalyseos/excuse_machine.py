"""The Excuse Machine: Annalyse's n-gram language model from IST 2563 Module 14.

Counts which word follows which, turns counts into probabilities, applies a temperature,
and writes one word at a time. Used in AnnalyseOS as:
  - a comparison chatbot for limit tests (it cannot count or know facts), and
  - a teaching demo of how language models generate text.
"""
from collections import Counter

import numpy as np

from ._excuses_data import EXCUSES


def context_of(words, i, order):
    return tuple(words[i - order:i])


def build_counts(sentences, order=1):
    counts = {}
    for sentence in sentences:
        words = ["<start>"] * order + sentence.split() + ["<end>"]
        for i in range(order, len(words)):
            counts.setdefault(context_of(words, i, order), Counter())[words[i]] += 1
    return counts


def next_word_probabilities(counts, context):
    table = counts[context]
    words = list(table.keys())
    total = sum(table.values())
    return words, np.array([table[w] for w in words]) / total


class ExcuseMachine:
    def __init__(self, sentences=EXCUSES, order=1, seed=0):
        self.sentences = list(sentences)
        self.order = order
        self.counts = build_counts(self.sentences, order)
        self.rng = np.random.default_rng(seed)

    def sample_next(self, context, temperature=1.0):
        words, p = next_word_probabilities(self.counts, context)
        adjusted = p ** (1 / temperature)
        adjusted = adjusted / adjusted.sum()
        return words[self.rng.choice(len(words), p=adjusted)]

    def generate(self, temperature=1.0, max_words=25):
        context_words, result = ["<start>"] * self.order, []
        while len(result) < max_words:
            word = self.sample_next(context_of(context_words, len(context_words), self.order), temperature)
            if word == "<end>":
                break
            result.append(word)
            context_words.append(word)
        return " ".join(result)

    def copy_rate(self, n=300, temperature=1.0):
        """Share of generated sentences that copy training data (Module 14, Step 5)."""
        train = set(self.sentences)
        return sum(self.generate(temperature) in train for _ in range(n)) / n

    def reply(self, message: str) -> str:
        """As a 'chatbot' it ignores the question: it can only predict likely next words."""
        return self.generate(temperature=1.0)
