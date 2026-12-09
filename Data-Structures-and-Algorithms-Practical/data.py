import csv
from pathlib import Path


CSV_FILE = Path(__file__).resolve().parent / "data" / "Sample - Superstore.csv"


def load_data():
    """Load the original Superstore transactions without changing the CSV."""
    with CSV_FILE.open(mode="r", encoding="latin-1", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None:
            raise ValueError(f"The dataset has no header row: {CSV_FILE}")
        return list(reader)


business_data = load_data()


if __name__ == "__main__":
    print("\n========================================")
    print("        PHASE 1 - DATASET INPUT")
    print("========================================")
    print("Dataset:", CSV_FILE.name)
    print("Total records loaded:", len(business_data))
    print("Total columns:", len(business_data[0]) if business_data else 0)
    if business_data:
        print("\nFirst record:")
        print(business_data[0])
    print("\nDataset loading completed.")
