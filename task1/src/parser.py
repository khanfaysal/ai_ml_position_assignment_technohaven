import re


def split_row(line: str) -> list[str]:
    """Split one markdown table line into a list of cells."""
    # Remove only one pipe from each side, so empty edge cells are kept
    line = line.strip().removeprefix("|").removesuffix("|")
    return [cell.strip() for cell in line.split("|")]


def is_separator(cells: list[str]) -> bool:
    """Return True for the |---|---| line below the header."""
    return all(re.fullmatch(r":?-+:?", cell) for cell in cells)


def parse_markdown(md: str) -> list[list[str]]:
    """Convert a markdown table into a grid (list of rows)."""
    grid = [split_row(line) for line in md.splitlines() if "|" in line]

    # Only the second line can be a separator, a data row may also contain "-"
    if len(grid) > 1 and is_separator(grid[1]):
        grid.pop(1)

    return grid


def to_markdown(grid: list[list[str]]) -> str:
    """Convert a grid back into a markdown table. The first row is the header."""
    if not grid:
        return ""

    # Fill short rows with empty cells, so every row has the same width
    width = max(len(row) for row in grid)
    rows = [row + [""] * (width - len(row)) for row in grid]

    lines = ["| " + " | ".join(row) + " |" for row in rows]
    lines.insert(1, "| " + " | ".join(["---"] * width) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(split_row("| Assets |  | 2021 |"))
    print(split_row("||a|"))
    print(parse_markdown("| a |  | c |\n|---|---|---|\n|  | 2 |  |"))
