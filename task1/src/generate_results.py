import csv
import json
from pathlib import Path

from correction import correct_table
from data_split import split_dataset
from profiling import load_dataset

RESULTS_DIR = Path(__file__).parent.parent / "results"


# Write tables to a markdown file, each under its record number
def write_markdown(path, tables):
    sections = [f"## Record {number}\n\n{table}" for number, table in tables]
    path.write_text("\n\n".join(sections) + "\n", encoding="utf-8")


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

    write_markdown(RESULTS_DIR / "corrected_tables.md", enumerate(tables, start=1))

    print(f"Saved {len(tables)} tables to {RESULTS_DIR}")


# Turn the saved LLM answers for the test rows into readable markdown files
def save_llm_results():
    rows = load_dataset()
    _, test = split_dataset(rows)
    test_tables = {row["raw_response"] for row in test}

    for json_path in sorted(RESULTS_DIR.glob("llm_*.json")):
        answers = json.loads(json_path.read_text(encoding="utf-8"))
        tables = [
            (number, answers[row["raw_response"]])
            for number, row in enumerate(rows, start=1)
            if row["raw_response"] in test_tables and row["raw_response"] in answers
        ]
        md_path = RESULTS_DIR / f"{json_path.stem}.md"
        write_markdown(md_path, tables)
        print(f"Saved {len(tables)} tables to {md_path.name}")


if __name__ == "__main__":
    save_results()
    save_llm_results()
