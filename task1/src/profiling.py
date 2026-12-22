
import csv
import re
from pathlib import Path

from parser import parse_markdown

# Numbers with thousand separators, e.g. 1,440,480 or 1.440.480
NUMBER = re.compile(r"\(?-?\d{1,3}(?:[.,]\d{3})+\)?")


def load_dataset():
    csv_path = (
        Path(__file__).parent.parent
        / "data"
        / "raw"
        / "task.csv"
    )

    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    with open(csv_path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    return rows


def get_table_structure(markdown):
    table_lines = [
        line.strip()
        for line in markdown.splitlines()
        if "|" in line
    ]

    column_counts = []

    for line in table_lines:
        cells = line.strip().strip("|").split("|")
        column_counts.append(len(cells))

    return {
        "table_lines": len(table_lines),
        "column_counts": sorted(set(column_counts)),
    }


def profile_dataset():
    rows = load_dataset()

    print("========== DATASET PROFILE ==========")
    print("Total records:", len(rows))

    print("\n========== RECORD STRUCTURE COMPARISON ==========")

   
    for index, row in enumerate(rows, start=1):
        raw = row.get("raw_response") or ""
        benchmark = row.get("response") or ""

        raw_structure = get_table_structure(raw)
        benchmark_structure = get_table_structure(benchmark)

        raw_patterns = detect_metadata_and_headers(raw)

        print("  Metadata lines:", raw_patterns["metadata_lines"])
        print("  Possible header lines:", raw_patterns["possible_header_lines"])

        if index <= 5:
            print("\n--- FIRST 8 RAW TABLE LINES ---")

            table_lines = [
                line.strip()
                for line in raw.splitlines()
                if "|" in line
            ]

            for line_number, line in enumerate(table_lines[:8], start=1):
                print(f"Line {line_number}: {line}")

            print("\n--- DETECTED CANDIDATES ---")

            all_lines = raw.splitlines()

            for line_number in raw_patterns["metadata_lines"]:
                print(f"Metadata: {all_lines[line_number - 1]}")

            for line_number in raw_patterns["possible_header_lines"]:
                print(f"Header: {all_lines[line_number - 1]}")

        print(f"\nRecord {index}")
        print(
            f"Raw: {raw_structure['table_lines']} lines, "
            f"columns {raw_structure['column_counts']}"
        )
        print(
            f"Benchmark: {benchmark_structure['table_lines']} lines, "
            f"columns {benchmark_structure['column_counts']}"
        )
    print("\n========== DETECTION SUMMARY ==========")

    total_metadata = 0
    total_headers = 0

    for index, row in enumerate(rows, start=1):
        raw = row.get("raw_response") or ""

        patterns = detect_metadata_and_headers(raw)

        total_metadata += len(patterns["metadata_lines"])
        total_headers += len(patterns["possible_header_lines"])

        print(
            f"Record {index}: "
            f"Metadata = {len(patterns['metadata_lines'])}, "
            f"Headers = {len(patterns['possible_header_lines'])}"
        )

    print("\nTotal metadata candidates:", total_metadata)
    print("Total header candidates:", total_headers)

def is_year_or_date_cell(cell):
    cleaned = cell.strip().lower().replace(" ", "")

    months = (
        "january", "february", "march", "april",
        "may", "june", "july", "august",
        "september", "october", "november", "december"
    )

    if re.fullmatch(r"(19|20)\d{2}", cleaned):
        return True

    if any(
        re.fullmatch(r"\d{1,2}" + month, cleaned)
        for month in months
    ):
        return True

    return False

def detect_metadata_and_headers(markdown):
    lines = markdown.splitlines()

    metadata_keywords = [
        "in thousands of",
        "in bdt",
        "statement of",
        "year ended",
        "as at",
    ]

    header_keywords = [
        "notes",
        "description",
        "particulars",
    ]

    metadata_lines = []
    repeated_header_lines = []

    for line_number, line in enumerate(lines, start=1):
        cleaned = line.strip().lower()

        if not cleaned or "|" not in cleaned:
            continue

        cells = [
            cell.strip().lower()
            for cell in cleaned.strip("|").split("|")
        ]

        # Detect metadata rows
        if any(keyword in cleaned for keyword in metadata_keywords):
            metadata_lines.append(line_number)
            continue

        # Ignore long explanatory sentences
        if len(cleaned.split()) > 12:
            continue

        # Detect common header labels
        has_header_keyword = any(
            keyword in cleaned
            for keyword in header_keywords
        )

        # Detect year/date-like values
        has_year_or_date = any(
            is_year_or_date_cell(cell)
            for cell in cells
            )

        if has_header_keyword and has_year_or_date:
            repeated_header_lines.append(line_number)

        # Detect headers containing only year/date values
        elif (
            len(cells) >= 2
            and all(
                 is_year_or_date_cell(cell)
                for cell in cells
                if cell
        )
            and sum(bool(cell) for cell in cells) >= 2
        ):
            repeated_header_lines.append(line_number)

    return {
        "metadata_lines": metadata_lines,
        "possible_header_lines": repeated_header_lines,
    }


def find_number_errors(grid):
    """Find numbers with a dot instead of a comma, e.g. 1.440.480."""
    return [
        cell
        for row in grid[1:]
        for cell in row
        if NUMBER.fullmatch(cell) and "." in cell
    ]


def find_text_errors(grid):
    """Find text with a dot instead of a comma, e.g. 'Property. plant'."""
    return [
        cell
        for row in grid[1:]
        for cell in row
        if re.search(r"[A-Za-z]\. [a-z]", cell)
    ]


def find_duplicate_columns(grid):
    """Find column pairs where at least 90% of the numbers are the same."""
    columns = list(zip(*grid[1:]))
    duplicates = []

    for i in range(len(columns)):
        for j in range(i + 1, len(columns)):
            pairs = [
                (a, b)
                for a, b in zip(columns[i], columns[j])
                if a and b and re.search(r"\d", a + b)
            ]
            same = sum(a == b for a, b in pairs)

            # Skip columns with too few numbers to compare
            if len(pairs) >= 3 and same / len(pairs) >= 0.9:
                duplicates.append((i, j))

    return duplicates


def error_summary():
    """Count each error type in the raw and the benchmark tables."""
    rows = load_dataset()
    checks = [find_number_errors, find_text_errors, find_duplicate_columns]

    print("\n========== ERROR SUMMARY ==========")

    for column in ("raw_response", "response"):
        grids = [parse_markdown(row[column]) for row in rows]
        print(f"\n{column}")

        for check in checks:
            results = [check(grid) for grid in grids]
            print(
                f"  {check.__name__}: "
                f"records = {sum(map(bool, results))}, "
                f"total = {sum(map(len, results))}"
            )


if __name__ == "__main__":
    profile_dataset()
    error_summary()
