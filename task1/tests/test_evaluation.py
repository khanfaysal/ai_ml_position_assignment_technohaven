import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from evaluation import average_score, cell_jaccard, cell_scores
from profiling import load_dataset


def test_cell_jaccard():
    assert cell_jaccard("Total assets", "Total assets") == 1.0
    assert cell_jaccard("Total assets", "Total current assets") == 2 / 3
    assert cell_jaccard("1.440.480", "1,440,480") == 0.0


def test_empty_and_missing_cells():
    assert cell_jaccard("", "") == 1.0
    assert cell_jaccard(None, "500") == 0.0


def test_missing_column_scores_zero():
    small = "| a |\n|---|\n| 1 |"
    big = "| a | b |\n|---|---|\n| 1 | 2 |"
    assert cell_scores(small, big) == [1.0, 0.0, 1.0, 0.0]


def test_same_tables_score_one():
    tables = [row["response"] for row in load_dataset()]
    assert average_score(tables, tables) == 1.0


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("PASSED", name)