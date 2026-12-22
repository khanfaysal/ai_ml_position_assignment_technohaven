import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from parser import parse_markdown, split_row, to_markdown
from profiling import load_dataset


def test_split_row_keeps_empty_cells():
    assert split_row("| Assets |  | 2021 |") == ["Assets", "", "2021"]
    assert split_row("||a|") == ["", "a"]


def test_parse_removes_separator():
    md = "| a |  | c |\n|:---|---|---:|\n|  | 2 |  |"
    assert parse_markdown(md) == [["a", "", "c"], ["", "2", ""]]


def test_parse_keeps_dash_data_row():
    md = "| a | b |\n|---|---|\n| - | - |"
    assert parse_markdown(md) == [["a", "b"], ["-", "-"]]


def test_to_markdown_fills_short_rows():
    expected = "| a | b |\n| --- | --- |\n| 1 |  |"
    assert to_markdown([["a", "b"], ["1"]]) == expected


def test_empty_input():
    assert parse_markdown("") == []
    assert to_markdown([]) == ""


def test_all_dataset_tables_survive_round_trip():
    for number, row in enumerate(load_dataset(), start=1):
        for column in ("raw_response", "response"):
            grid = parse_markdown(row[column])
            assert grid, f"record {number} {column} is empty"
            assert parse_markdown(to_markdown(grid)) == grid, (
                f"record {number} {column} changed"
            )


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("PASSED", name)
