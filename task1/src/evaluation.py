from itertools import zip_longest

from parser import parse_markdown
from profiling import load_dataset


def cell_jaccard(a, b):
    """Jaccard similarity between two cells. None means the cell is missing."""
    if a is None or b is None:
        return 0.0

    words_a = set(a.split())
    words_b = set(b.split())

    if not words_a and not words_b:
        return 1.0

    return len(words_a & words_b) / len(words_a | words_b)


def cell_scores(predicted, expected):
    """Compare two markdown tables cell by cell, using the same position."""
    scores = []

    for row_a, row_b in zip_longest(
        parse_markdown(predicted), parse_markdown(expected), fillvalue=[]
    ):
        for a, b in zip_longest(row_a, row_b):
            scores.append(cell_jaccard(a, b))

    return scores


def average_score(predictions, expected):
    """Average over all cells of all tables."""
    scores = []

    for predicted, correct in zip(predictions, expected):
        scores.extend(cell_scores(predicted, correct))

    return sum(scores) / len(scores) if scores else 0.0


if __name__ == "__main__":
    rows = load_dataset()
    baseline = average_score(
        [row["raw_response"] for row in rows],
        [row["response"] for row in rows],
    )
    print(f"Baseline (raw vs response): {baseline:.4f}")