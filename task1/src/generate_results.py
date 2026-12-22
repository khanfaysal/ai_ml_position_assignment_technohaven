import csv
from pathlib import Path

from correction import correct_table
from profiling import load_dataset

RESULTS_DIR = Path(__file__).parent.parent / "results"


# Save all corrected tables as one CSV file and one markdown file
def save_results():
    rows = load_dataset()
    tables = [correct_table(row["raw_response"]) for row in rows]
    RESULTS_DIR.mkdir(exist_ok=True)

    csv_path = RESULTS_DIR / "corrected_tables.csv"
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["record", "corrected_response"])
        writer.writerows(enumerate(tables, start=1))

    md_path = RESULTS_DIR / "corrected_tables.md"
    sections = [
        f"## Record {number}\n\n{table}"
        for number, table in enumerate(tables, start=1)
    ]
    md_path.write_text("\n\n".join(sections) + "\n", encoding="utf-8")

    print(f"Saved {len(tables)} tables to {RESULTS_DIR}")


if __name__ == "__main__":
    save_results()
