
import csv
import sys
from pathlib import Path


def inspect_dataset():
    sys.stdout.reconfigure(encoding="utf-8")

# Locate CSV file
    csv_path = (
        Path(__file__).parent.parent
        / "data"
        / "raw"
        / "task.csv"
    )
    
    
# Check if the CSV file exists
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")


# Load CSV data
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        print("CSV Columns:", reader.fieldnames)

        rows = list(reader)


# Display the total number of rows in the dataset
    print("\nTotal Rows:", len(rows))

    if not rows:
        print("Dataset is empty!")
        return


# Inspect the first 3 rows of the dataset
    for index, row in enumerate(rows[:3], start=1):
        print(f"\n========== ROW {index}: RAW RESPONSE ==========")
        print(row.get("raw_response", "Column not found"))

        print(f"\n========== ROW {index}: BENCHMARK RESPONSE ==========")
        print(row.get("response", "Column not found"))

    # Inspect a specific record (Record 7)
    record_number = 7

    if 1 <= record_number <= len(rows):
        row = rows[record_number - 1]

        print(f"\n========== RECORD {record_number}: RAW RESPONSE ==========")
        print(row.get("raw_response", "Column not found"))

        print(f"\n========== RECORD {record_number}: BENCHMARK RESPONSE ==========")
        print(row.get("response", "Column not found"))
    else:
        print(f"\nRecord {record_number} is not available.")



    # Analyze the structure of all records in the dataset
    print("\n========== ALL RECORDS STRUCTURE ANALYSIS ==========")

    all_column_counts = set()
    representative_records = {}

    for index, row in enumerate(rows, start=1):
        raw_response = row.get("raw_response") or ""

        table_lines = [
            line.strip()
            for line in raw_response.splitlines()
            if "|" in line
        ]

        column_counts = {
            len(line.strip().strip("|").split("|"))
            for line in table_lines
        }

        all_column_counts.update(column_counts)
        for count in column_counts:
            if count not in representative_records:
                representative_records[count] = index

        print(
            f"Record {index}: "
            f"Table lines = {len(table_lines)}, "
            f"Column counts = {sorted(column_counts)}"
        )



    # Step 7: Display structural summary
    print("\n========== STRUCTURE SUMMARY ==========")
    print("Total records:", len(rows))
    print("Different column counts:", sorted(all_column_counts))
    print("Representative records:", representative_records)



    # Step 8: Inspect the empty CSV header column
    if "" in (reader.fieldnames or []):
        print("\n========== EMPTY CSV HEADER ANALYSIS ==========")

        for index, row in enumerate(rows[:10], start=1):
            print(f"Record {index}: {row.get('', '')!r}")



    # Inspect representative records
    print("\n========== REPRESENTATIVE RECORDS ==========")

    for column_count, record_number in representative_records.items():

        row = rows[record_number - 1]

        print(
            f"\n========== COLUMN COUNT: {column_count} | "
            f"RECORD: {record_number} =========="
        )

        print("\n--- RAW RESPONSE ---")
        print(row.get("raw_response", ""))

        print("\n--- BENCHMARK RESPONSE ---")
        print(row.get("response", ""))

if __name__ == "__main__":
    inspect_dataset()
