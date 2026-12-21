
import csv
from pathlib import Path


def inspect_dataset():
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

        print("CSV Columns:", reader.fieldnames)

        rows = list(reader)

    print("\nTotal Rows:", len(rows))

    if not rows:
        print("Dataset is empty!")
        return

    for index, row in enumerate(rows[:3], start=1):
        print(f"\n========== ROW {index}: RAW RESPONSE ==========")
        print(row.get("raw_response", "Column not found"))

        print(f"\n========== ROW {index}: BENCHMARK RESPONSE ==========")
        print(row.get("response", "Column not found"))


if __name__ == "__main__":
    inspect_dataset()
