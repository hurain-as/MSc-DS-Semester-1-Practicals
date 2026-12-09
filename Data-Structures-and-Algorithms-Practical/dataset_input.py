"""Dataset input inspection shared by the terminal and graphical demonstrations."""

from data import CSV_FILE, load_data


def inspect_dataset_input():
    """Load the project CSV and return a small, data-derived input summary."""
    records = load_data()
    if not records:
        raise ValueError(f"The dataset contains no transaction records: {CSV_FILE}")
    columns = list(records[0].keys())
    return {
        "filename": CSV_FILE.name,
        "source": str(CSV_FILE),
        "record_count": len(records),
        "column_count": len(columns),
        "columns": columns,
        "sample_records": records[:5],
        "records": records,
    }
