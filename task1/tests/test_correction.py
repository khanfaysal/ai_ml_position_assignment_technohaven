import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from correction import (
    bold_headings,
)

def test_bold_headings():
    grid = [["Item", "2021"], ["Assets", ""], ["Cash", "5"]]
    assert bold_headings(grid) == [["Item", "2021"], ["**Assets**", ""], ["Cash", "5"]]


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("PASSED", name)