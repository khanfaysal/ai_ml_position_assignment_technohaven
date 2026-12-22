import random

from evaluation import average_score
from profiling import load_dataset


def split_dataset(rows, test_size=0.3, seed=42):
    # Split unique tables, so copies of a table stay on the same side
    tables = sorted({row["raw_response"] for row in rows})
    random.Random(seed).shuffle(tables)
    test_tables = set(tables[:round(len(tables) * test_size)])

    train = [row for row in rows if row["raw_response"] not in test_tables]
    test = [row for row in rows if row["raw_response"] in test_tables]
    return train, test


if __name__ == "__main__":
    train, test = split_dataset(load_dataset())

    for name, part in (("Train", train), ("Test", test)):
        score = average_score(
            [row["raw_response"] for row in part],
            [row["response"] for row in part],
        )
        print(f"{name}: {len(part)} rows, baseline = {score:.4f}")