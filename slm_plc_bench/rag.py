"""Retrieval-augmented prompts: show the model a solved task similar to the one it must solve.

The library is the benchmark itself, used leave-one-out: for a task, only the 14 other tasks
(specification and verified reference code) can be retrieved, so a task never sees its own solution.
"""

import math
import random
import re
from collections import Counter

from slm_plc_bench.tasks import Task

TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


class BM25:
    """Okapi BM25 over a small list of documents."""

    def __init__(self, documents: list[str], k1: float = 1.5, b: float = 0.75):
        self.docs = [Counter(tokenize(d)) for d in documents]       # term frequencies per document
        self.lengths = [sum(doc.values()) for doc in self.docs]
        self.avg_length = sum(self.lengths) / len(self.lengths)
        self.k1, self.b = k1, b
        n = len(self.docs)
        df = Counter(word for doc in self.docs for word in doc)    # number of documents containing each word
        self.idf = {word: math.log(1 + (n - f + 0.5) / (f + 0.5)) for word, f in df.items()}

    def word_score(self, word: str, index: int) -> float:
        """Contribution of one query word to the score of one document."""
        doc = self.docs[index]
        if word not in doc:
            return 0.0
        norm = self.k1 * (1 - self.b + self.b * self.lengths[index] / self.avg_length)   # long documents are penalized
        return self.idf[word] * doc[word] * (self.k1 + 1) / (doc[word] + norm)

    def scores(self, query: str) -> list[float]:
        words = sorted(set(tokenize(query)))           # each query word once, in a fixed order
        return [sum(self.word_score(w, i) for w in words) for i in range(len(self.docs))]

    def explain(self, query: str, index: int, top: int = 3) -> list[tuple[str, float]]:
        """The query words that weigh most in the score of one document."""
        contributions = [(w, self.word_score(w, index)) for w in sorted(set(tokenize(query)))]
        return sorted((c for c in contributions if c[1] > 0), key=lambda c: c[1], reverse=True)[:top]


def similar_tasks(task: Task, tasks: list[Task], k: int = 1) -> list[Task]:
    """The k tasks whose specification is closest to this task's, never the task itself."""
    pool = [t for t in tasks if t.id != task.id]
    scores = BM25([t.spec for t in pool]).scores(task.spec)
    ranked = sorted(range(len(pool)), key=lambda i: scores[i], reverse=True)   # stable: ties keep task order
    return [pool[i] for i in ranked[:k]]


def random_tasks(task: Task, tasks: list[Task], k: int = 1, seed: int = 0) -> list[Task]:
    """Control condition: k tasks drawn at random from the same pool, the same at every repeat."""
    pool = [t for t in tasks if t.id != task.id]
    return random.Random(f"{seed}:{task.id}").sample(pool, k)


def examples_for(task: Task, tasks: list[Task], prompt: str, k: int = 1) -> list[Task]:
    """Solved examples to show before the task: retrieved ("rag"), drawn at random ("random"), or none."""
    if prompt == "rag":
        return similar_tasks(task, tasks, k)
    if prompt == "random":
        return random_tasks(task, tasks, k)
    return []
