import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from correction import (
    bold_headings,
    correct_table,
    drop_duplicate_columns,
    drop_unit_rows,
    fix_header,
    fix_numbers,
    fix_text,
    merge_repeated_rows,
)
from parser import parse_markdown
from profiling import load_dataset


def test_bold_headings():
    grid = [["Item", "2021"], ["Assets", ""], ["Cash", "5"]]
    assert bold_headings(grid) == [["Item", "2021"], ["**Assets**", ""], ["Cash", "5"]]


def test_fix_header():
    grid = [["0", "1", "2"], ["", "", "In BDT"], ["", "Notes", "2021"], ["Cash", "5", "1,000"]]
    assert fix_header(grid) == [["Description", "Notes", "2021"], ["Cash", "5", "1,000"]]


def test_drop_duplicate_columns():
    grid = [["Item", "2021", ""], ["Cash", "1,000", "1,000"], ["Land", "2,000", "2,000"]]
    assert drop_duplicate_columns(grid) == [["Item", "2021"], ["Cash", "1,000"], ["Land", "2,000"]]


def test_fix_numbers_keeps_note_numbers():
    grid = [["Item", "Note", "2021"], ["Cash", "9.1", "1.440.480"]]
    assert fix_numbers(grid)[1] == ["Cash", "9.1", "1,440,480"]


def test_fix_text_keeps_list_letters():
    grid = [["Item"], ["Property. plant"], ["A. Cash flows"]]
    assert fix_text(grid) == [["Item"], ["Property, plant"], ["A. Cash flows"]]


def test_drop_unit_rows():
    grid = [["Item", "2021"], ["", "BDT"], ["Cash", "5"]]
    assert drop_unit_rows(grid) == [["Item", "2021"], ["Cash", "5"]]


def test_merge_repeated_rows():
    copies = [["Item", "2021", "2020"], ["Cash", "1", ""], ["Cash", "1", "2"]]
    assert merge_repeated_rows(copies) == [["Item", "2021", "2020"], ["Cash", "1", "2"]]

    different = [["Item", "2021"], ["Tax", "3"], ["Tax", "4"]]
    assert merge_repeated_rows(different) == different


def test_uneven_rows_keep_all_cells():
    raw = "| 0 | 1 | 2 |\n|---|---|---|\n|  | 2021 | 2020 |\n| Cash | 1,000 |\n| Land | 2,000 | 3,000 |"
    assert "3,000" in correct_table(raw)


def test_empty_input():
    assert correct_table("") == ""


def test_all_corrected_tables_are_well_formed():
    for number, row in enumerate(load_dataset(), start=1):
        grid = parse_markdown(correct_table(row["raw_response"]))
        assert len(grid) > 1, f"record {number} is empty"
        assert len({len(cells) for cells in grid}) == 1, f"record {number} is uneven"


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("PASSED", name)
