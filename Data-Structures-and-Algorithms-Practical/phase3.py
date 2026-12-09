import copy
import math
from statistics import fmean, median

from data import business_data
from heap import BusinessPriorityQueue
from linear_search import linear_search, linear_search_all
from binary_search import binary_search, binary_search_all
from sorting import merge_sort_records, quick_sort_records


def _normalise_search_key(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if text == "":
        return None
    try:
        return float(text)
    except ValueError:
        return text.lower()


def _key_for_sort(record, field_name):
    value = record.get(field_name)
    if value is None or str(value).strip() == "":
        raise ValueError(f"Field '{field_name}' is missing or empty.")
    try:
        numeric = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Field '{field_name}' must be numeric; received {value!r}.") from error
    if not math.isfinite(numeric):
        raise ValueError(f"Field '{field_name}' must be finite.")
    return numeric


def find_records_by_linear_search(target, field_name="Order ID", records=None, find_all=True):
    dataset = business_data if records is None else records
    result = linear_search_all(dataset, target, field_name) if find_all else linear_search(dataset, target, field_name)
    return result


def find_records_by_binary_search(target, field_name="Order ID", records=None, find_all=True):
    dataset = business_data if records is None else records
    if not dataset:
        return [] if find_all else None
    sorted_data = sorted(copy.deepcopy(dataset), key=lambda record: _normalise_search_key(record.get(field_name)))
    return binary_search_all(sorted_data, target, field_name) if find_all else binary_search(sorted_data, target, field_name)


def sort_records_by_merge(records, field_name="Sales", reverse=False):
    return merge_sort_records(records, field_name, reverse=reverse)


def sort_records_by_quick(records, field_name="Sales", reverse=False):
    return quick_sort_records(records, field_name, reverse=reverse)


def build_business_priority_queue(records, field_name="Sales"):
    return BusinessPriorityQueue(records, field_name=field_name)


def run_linear_search_demo():
    print("\nPHASE 3 - LINEAR SEARCH")
    search_field = input("Search field (Order ID/Product Name/Customer Name/Product ID) [Order ID]: ") or "Order ID"
    search_value = input("Search value: ").strip()
    matches, comparisons = linear_search(business_data, search_value, search_field, find_all=True, return_stats=True)
    print(f"Search field: {search_field}")
    print(f"Search value: {search_value}")
    print(f"Records examined: {len(business_data)}")
    print(f"Comparisons: {comparisons}")
    print(f"Matching records: {len(matches)}")
    if matches:
        for record in matches[:5]:
            print(f"- Order ID: {record['Order ID']} | Product: {record['Product Name']} | Sales: {record['Sales']} | Profit: {record['Profit']}")
    else:
        print("No matching transaction found.")
    print("Time complexity: O(n) because each record is checked once unless a match is found earlier.")
    return {"target": search_value, "field_name": search_field}


def run_binary_search_demo():
    print("\nPHASE 3 - BINARY SEARCH")
    search_field = input("Sorted field (Order ID/Row ID) [Order ID]: ") or "Order ID"
    search_value = input("Search value: ").strip()
    if not search_value:
        print("Search skipped; enter a non-empty search value.")
        return {"target": search_value, "field_name": search_field}
    sorted_copy = sorted(copy.deepcopy(business_data), key=lambda record: _normalise_search_key(record.get(search_field)))
    matches, comparisons = binary_search(sorted_copy, search_value, search_field, find_all=True, return_stats=True)
    print(f"Search field: {search_field}")
    print(f"Search value: {search_value}")
    print(f"Sorted copy created for {len(sorted_copy)} records. Original dataset is unchanged.")
    print(f"Binary-search comparisons: {comparisons}")
    if matches:
        print(f"Found {len(matches)} matching record(s).")
        for record in matches[:5]:
            print(f"- Order ID: {record['Order ID']} | Product: {record['Product Name']} | Sales: {record['Sales']} | Profit: {record['Profit']}")
    else:
        print("No matching transaction found in the sorted representation.")
    print("Time complexity: O(log n) on the sorted copy, but sorting preparation costs O(n log n).")
    return {"target": search_value, "field_name": search_field}


def run_merge_sort_demo():
    print("\nPHASE 3 - MERGE SORT")
    field_name = input("Sort field (Sales/Profit/Quantity) [Sales]: ") or "Sales"
    order = input("Order [asc/desc] [asc]: ").strip().lower() or "asc"
    if order not in {"asc", "desc"}:
        raise ValueError("Sort order must be 'asc' or 'desc'.")
    sorted_records = sort_records_by_merge(business_data, field_name=field_name, reverse=(order == "desc"))
    print(f"Selected algorithm: Merge Sort")
    print(f"Dataset size: {len(sorted_records)}")
    print(f"Sort field: {field_name}")
    print(f"Sort order: {order.upper()}")
    print("Time complexity: O(n log n); each record is split and merged to preserve full transaction rows.")
    print("First 5 records:")
    for record in sorted_records[:5]:
        print(f"- Order ID: {record['Order ID']} | Product: {record['Product Name']} | {field_name}: {record[field_name]} | Profit: {record['Profit']}")
    return {"field_name": field_name, "reverse": order == "desc"}


def run_quick_sort_demo():
    print("\nPHASE 3 - QUICK SORT")
    field_name = input("Sort field (Sales/Profit/Quantity) [Sales]: ") or "Sales"
    order = input("Order [asc/desc] [asc]: ").strip().lower() or "asc"
    if order not in {"asc", "desc"}:
        raise ValueError("Sort order must be 'asc' or 'desc'.")
    sorted_records = sort_records_by_quick(business_data, field_name=field_name, reverse=(order == "desc"))
    print(f"Selected algorithm: Quick Sort")
    print(f"Dataset size: {len(sorted_records)}")
    print(f"Sort field: {field_name}")
    print(f"Sort order: {order.upper()}")
    print("Average time complexity: O(n log n). Worst case: O(n^2) when the pivot choice repeatedly divides poorly.")
    print("First 5 records:")
    for record in sorted_records[:5]:
        print(f"- Order ID: {record['Order ID']} | Product: {record['Product Name']} | {field_name}: {record[field_name]} | Profit: {record['Profit']}")
    return {"field_name": field_name, "reverse": order == "desc"}


def run_priority_queue_demo():
    print("\nPHASE 3 - PRIORITY QUEUE")
    field_name = input("Priority field (Sales/Profit/Quantity) [Profit]: ").strip() or "Profit"
    queue = build_business_priority_queue(business_data[:50], field_name=field_name)
    print(f"Inserted {len(queue)} actual transaction rows; higher {field_name} is processed first.")
    first = queue.peek()
    if first is None:
        print("No valid rows are available for priority processing.")
        return {"field_name": field_name}
    print(f"Next priority: {first['Order ID']} | {field_name}: {first[field_name]}")
    print("First 5 records removed by priority:")
    for _ in range(min(5, len(queue))):
        record = queue.pop()
        print(
            f"- {record['Order ID']} | {record['Product Name']} | "
            f"{field_name}: {record[field_name]}"
        )
    print(f"Remaining records in the review queue: {len(queue)}")
    print("Equal priorities retain source order; this is a temporary review, not a live alert policy.")
    return {"field_name": field_name}


def run_business_analysis_demo():
    print("\nPHASE 3 - BUSINESS ANALYSIS INTEGRATION")
    sales_values = [
        float(record["Sales"])
        for record in business_data
        if record.get("Sales") is not None and math.isfinite(float(record["Sales"]))
    ]
    profit_values = [
        float(record["Profit"])
        for record in business_data
        if record.get("Profit") is not None and math.isfinite(float(record["Profit"]))
    ]
    sales_top = sort_records_by_merge(business_data, field_name="Sales", reverse=True)[:10]
    profit_heap = build_business_priority_queue(business_data, field_name="Profit")
    profit_top = profit_heap.top_k(10)
    sales_row_ids = {record.get("Row ID") for record in sales_top}
    profit_row_ids = {record.get("Row ID") for record in profit_top}
    overlap = sales_row_ids & profit_row_ids

    print("Actual transaction data ranked by two selected measures:")
    print("Sales ranking: custom Merge Sort, descending.")
    print("Priority review: highest-profit transactions first, top 10.")
    print(
        f"Mean Sales: {fmean(sales_values):,.2f}; median Sales: "
        f"{median(sales_values):,.2f}; rows with numeric Sales: {len(sales_values)}."
    )
    print(
        f"Mean Profit: {fmean(profit_values):,.2f}; median Profit: "
        f"{median(profit_values):,.2f}; rows with numeric Profit: {len(profit_values)}."
    )
    print(f"Transaction-row overlap between both top-10 rankings: {len(overlap)}.")
    print("Top 10 sales transactions (Merge Sort):")
    for record in sales_top:
        print(f"- Order ID: {record['Order ID']} | Product: {record['Product Name']} | Sales: {record['Sales']} | Profit: {record['Profit']}")
    print("Top 10 profit transactions (priority queue):")
    for record in profit_top:
        print(f"- Order ID: {record['Order ID']} | Product: {record['Product Name']} | Profit: {record['Profit']} | Sales: {record['Sales']}")
    print("This is transaction-level analysis; it does not claim to identify unique orders or products unless those are explicitly counted.")
    return {
        "sales_top_row_ids": sorted(str(value) for value in sales_row_ids if value is not None),
        "profit_top_row_ids": sorted(str(value) for value in profit_row_ids if value is not None),
        "overlap_count": len(overlap),
    }


def print_phase3_summary():
    print("\nPHASE 3 - TEST / SUMMARY")
    print(f"Dataset transactions: {len(business_data)}")
    print(f"Columns: {len(business_data[0]) if business_data else 0}")
    print("Algorithms available: Linear Search, Binary Search, Merge Sort, Quick Sort, Priority Queue")
    print("Business focus: actual Superstore transactions sorted by Sales and Profit using the real dataset.")
    print("Key rule: the original CSV is never modified; all search and sorting operations work on copies.")


def print_phase3_menu():
    print("\nPHASE 3 - ADVANCED SEARCH AND SORTING")
    print("1. Linear Search")
    print("2. Binary Search")
    print("3. Merge Sort")
    print("4. Quick Sort")
    print("5. Priority Queue - process highest-priority records first")
    print("6. Business Analysis Integration")
    print("7. Phase 3 Test / Summary")
    print("0. Back")


def run_phase3_menu():
    while True:
        print_phase3_menu()
        try:
            choice = input("\nEnter your choice: ").strip()
        except EOFError:
            print("\nInput stream ended. Returning to the main menu.")
            break
        except KeyboardInterrupt:
            print("\nInterrupted. Returning to the main menu.")
            break

        if choice == "0":
            print("Returning to the main menu.")
            break

        if choice == "1":
            print("\nPHASE 3 - LINEAR SEARCH")
            search_field = input("Search field (Order ID/Product Name/Customer ID) [Order ID]: ") or "Order ID"
            search_value = input("Search value: ").strip()
            matches, comparisons = linear_search(business_data, search_value, search_field, find_all=True, return_stats=True)
            print(f"Search field: {search_field}")
            print(f"Search value: {search_value}")
            print(f"Records examined: {len(business_data)}")
            print(f"Comparisons: {comparisons}")
            print(f"Matching records: {len(matches)}")
            if matches:
                for record in matches[:5]:
                    print(f"- {record['Order ID']} | {record['Product Name']} | Sales: {record['Sales']}")
            else:
                print("No matching transaction found.")

        elif choice == "2":
            print("\nPHASE 3 - BINARY SEARCH")
            search_field = input("Sorted field (Order ID/Product Name/Customer ID/Sales) [Order ID]: ") or "Order ID"
            search_value = input("Search value: ").strip()
            sorted_copy = sorted(copy.deepcopy(business_data), key=lambda record: _normalise_search_key(record.get(search_field)))
            matches, comparisons = binary_search(sorted_copy, search_value, search_field, find_all=True, return_stats=True)
            print(f"Search field: {search_field}")
            print(f"Search value: {search_value}")
            print(f"Sorted copy created for {len(sorted_copy)} records. Original dataset is unchanged.")
            print(f"Comparisons: {comparisons}")
            if matches:
                print(f"Found {len(matches)} matching record(s).")
                for record in matches[:5]:
                    print(f"- {record['Order ID']} | {record['Product Name']} | Sales: {record['Sales']}")
            else:
                print("No matching transaction found.")

        elif choice == "3":
            print("\nPHASE 3 - MERGE SORT")
            field_name = input("Sort field (Sales/Profit/Quantity) [Sales]: ") or "Sales"
            order = input("Order [asc/desc] [asc]: ").strip().lower() or "asc"
            sorted_records = sort_records_by_merge(business_data, field_name=field_name, reverse=(order == "desc"))
            print(f"Selected algorithm: Merge Sort")
            print(f"Dataset size: {len(sorted_records)}")
            print(f"Sort field: {field_name}")
            print(f"Sort order: {order.upper()}")
            print("Time complexity: O(n log n) average and worst-case because the dataset is repeatedly split and merged.")
            print("First 5 records:")
            for record in sorted_records[:5]:
                print(f"- {record['Order ID']} | {record['Product Name']} | {field_name}: {record[field_name]}")

        elif choice == "4":
            print("\nPHASE 3 - QUICK SORT")
            field_name = input("Sort field (Sales/Profit/Quantity) [Sales]: ") or "Sales"
            order = input("Order [asc/desc] [asc]: ").strip().lower() or "asc"
            sorted_records = sort_records_by_quick(business_data, field_name=field_name, reverse=(order == "desc"))
            print(f"Selected algorithm: Quick Sort")
            print(f"Dataset size: {len(sorted_records)}")
            print(f"Sort field: {field_name}")
            print(f"Sort order: {order.upper()}")
            print("Average time complexity: O(n log n). Worst case: O(n^2) when the pivot repeatedly splits badly.")
            print("First 5 records:")
            for record in sorted_records[:5]:
                print(f"- {record['Order ID']} | {record['Product Name']} | {field_name}: {record[field_name]}")

        elif choice == "5":
            print("\nPHASE 3 - PRIORITY QUEUE")
            field_name = input("Priority field (Sales/Profit/Quantity) [Sales]: ") or "Sales"
            queue = BusinessPriorityQueue(business_data[:50], field_name=field_name)
            print(f"Selected priority field: {field_name}")
            print(f"Pending records: {len(queue)}")
            print(f"Current highest priority record: {queue.peek()['Order ID']} | {queue.peek()['Product Name']} | {field_name}: {queue.peek()[field_name]}")
            top_k = queue.top_k(5)
            print("Top 5 records:")
            for record in top_k:
                print(f"- {record['Order ID']} | {record['Product Name']} | {field_name}: {record[field_name]}")
            removed = queue.pop()
            print(f"Removed highest-priority item: {removed['Order ID']} | {field_name}: {removed[field_name]}")
            print(f"Records still waiting: {len(queue)}")

        elif choice == "6":
            print("\nPHASE 3 - BUSINESS ANALYSIS INTEGRATION")
            print("Business queries using the real Superstore dataset:")
            print("A. Search for a product or Order ID using linear or binary search.")
            print("B. Rank transactions by Sales or Profit using Merge Sort or Quick Sort.")
            print("C. Review high-priority transactions using the priority queue.")
            print("D. Keep the original dataset untouched while all analysis happens on copies.")
            print("E. Distinguish transaction rows from unique orders: an Order ID can repeat across multiple CSV rows.")
            print("Top 10 sales:")
            sales_top = sort_records_by_merge(business_data, field_name="Sales", reverse=True)[:10]
            for record in sales_top:
                print(f"- {record['Order ID']} | {record['Product Name']} | Sales: {record['Sales']}")

        elif choice == "7":
            print_phase3_summary()

        else:
            print("Invalid menu choice. Please select 0 to 7.")
