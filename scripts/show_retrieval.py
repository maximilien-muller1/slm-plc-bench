"""Show what retrieval finds for each task: the closest other task, the words that weigh most, and the random control.

Example: python -m scripts.show_retrieval
"""

from slm_plc_bench.rag import BM25, random_tasks
from slm_plc_bench.tasks import load_tasks


def main() -> None:
    tasks = load_tasks("tasks")
    for task in tasks:
        pool = [t for t in tasks if t.id != task.id]   # leave-one-out, as in similar_tasks
        bm25 = BM25([t.spec for t in pool])
        scores = bm25.scores(task.spec)
        best = max(range(len(pool)), key=lambda i: scores[i])   # first of equal maxima, as in similar_tasks
        words = ", ".join(word for word, _ in bm25.explain(task.spec, best))
        control = random_tasks(task, tasks)[0].id
        print(f"{task.id:27} -> {pool[best].id:27} score {scores[best]:4.1f}  "
              f"({words})  random: {control}")


if __name__ == "__main__":
    main()
