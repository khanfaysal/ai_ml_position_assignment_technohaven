import re

from data_split import split_dataset
from evaluation import average_score
from parser import parse_markdown, to_markdown
from profiling import load_dataset

YEAR = re.compile(r"(19|20)\d{2}|\d{1,2}-[A-Za-z]{3}-\d{2}")
AMOUNT = re.compile(r"\(?-?\d{1,3}([.,]\d{3})+\)?")
UNIT_WORDS = ("taka", "bdt", "thousand")
# A cell that holds only a currency unit, e.g. "BDT", "In Taka" or "BDT ('000)"
UNIT_CELL = re.compile(r"(in |amount in )?(bdt|taka|tk\.?|'?000'?)( ?\(?'?000'?\)?)?")
MAIN_HEADINGS = ("assets", "liabilities", "equity", "equity and liabilities")


# True for the fake first line: 0 | 1 | 2 | 3
def is_index_row(row):
    return row == [str(i) for i in range(len(row))]


# Return how many rows at the top belong to the header
def find_header_end(grid):
    end = 0
    for i, row in enumerate(grid):
        # The first row with a money amount is where the data starts
        if any(AMOUNT.fullmatch(cell) for cell in row):
            break
        text = " ".join(row)
        if YEAR.search(text) or "note" in text.lower():
            end = i + 1
    return end


# Join the header cells of one column into a single name
def merge_column(cells):
    parts = []
    for cell in cells:
        is_unit = any(word in cell.lower() for word in UNIT_WORDS)
        if cell and cell not in parts and not is_unit:
            parts.append(cell)

    # If there is a plain year, that is enough
    for part in parts:
        if re.fullmatch(r"(19|20)\d{2}", part):
            return part
    return " ".join(parts)


def fix_header(grid):
    if grid and is_index_row(grid[0]):
        grid = grid[1:]

    end = find_header_end(grid)
    if end == 0:
        return grid

    header = [merge_column(column) for column in zip(*grid[:end])]
    header[0] = header[0] or "Description"
    return [header] + grid[end:]


# Merge a column into the one on its left when it adds nothing new
def drop_duplicate_columns(grid):
    if len(grid) < 2:
        return grid

    header, body = grid[0], grid[1:]
    columns = [list(column) for column in zip(*body)]
    names = [header[0]]
    kept = [columns[0]]

    for name, column in zip(header[1:], columns[1:]):
        left = kept[-1]
        pairs = [(a, b) for a, b in zip(left, column) if a and b]
        same = sum(a == b for a, b in pairs)

        is_empty = not any(column)
        is_copy = bool(pairs) and same / len(pairs) >= 0.9
        is_split = not pairs and (not name or name == names[-1])

        if is_empty or is_copy or is_split:
            kept[-1] = [a or b for a, b in zip(left, column)]
            names[-1] = names[-1] or name
        else:
            kept.append(column)
            names.append(name)

    rows = [list(row) for row in zip(*kept)]
    return [names] + rows


# Change dots used as thousand separators into commas
def fix_numbers(grid):
    header, body = grid[:1], grid[1:]
    fixed = [
        [cell.replace(".", ",") if AMOUNT.fullmatch(cell) else cell for cell in row]
        for row in body
    ]
    return header + fixed


# Change "Property. plant" into "Property, plant"
def fix_text(grid):
    header, body = grid[:1], grid[1:]
    fixed = [
        [re.sub(r"(?<=[A-Za-z]{2})\. (?=[a-z])", ", ", cell) for cell in row]
        for row in body
    ]
    return header + fixed


# Remove rows that are empty or hold only a currency unit
def drop_unit_rows(grid):
    result = grid[:1]
    for row in grid[1:]:
        filled = [cell for cell in row if cell]
        if not all(UNIT_CELL.fullmatch(cell.lower()) for cell in filled):
            result.append(row)
    return result


# Merge a row into the one above when it is a full or partial copy of it
def merge_repeated_rows(grid):
    result = grid[:1]
    for row in grid[1:]:
        above = result[-1]
        pairs = list(zip(above, row))

        same_label = len(result) > 1 and row[0] and row[0] == above[0]
        no_conflict = all(a == b or not a or not b for a, b in pairs)
        # A heading and a data row can share a label, so a value must match too
        same_value = any(a and a == b for a, b in pairs[1:])

        if same_label and no_conflict and same_value:
            result[-1] = [a or b for a, b in pairs]
        else:
            result.append(row)
    return result


# Make the main section headings bold
def bold_headings(grid):
    result = grid[:1]
    for row in grid[1:]:
        is_heading = row[0].lower().rstrip(":") in MAIN_HEADINGS
        if is_heading and not any(row[1:]):
            row = [f"**{row[0]}**"] + row[1:]
        result.append(row)
    return result


def correct_table(raw_response):
    grid = parse_markdown(raw_response)
    width = max((len(row) for row in grid), default=0)
    grid = [row + [""] * (width - len(row)) for row in grid]
    grid = fix_header(grid)
    grid = drop_duplicate_columns(grid)
    grid = fix_numbers(grid)
    grid = fix_text(grid)
    grid = drop_unit_rows(grid)
    grid = merge_repeated_rows(grid)
    grid = bold_headings(grid)
    return to_markdown(grid)


if __name__ == "__main__":
    train, test = split_dataset(load_dataset())

    for name, part in (("Train", train), ("Test", test)):
        raw = [row["raw_response"] for row in part]
        expected = [row["response"] for row in part]
        corrected = [correct_table(table) for table in raw]

        before = average_score(raw, expected)
        after = average_score(corrected, expected)
        print(f"{name}: raw = {before:.4f}, rule-based = {after:.4f}")
