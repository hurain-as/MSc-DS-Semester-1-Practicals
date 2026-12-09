# Phase 3 - Search, Sorting, and Business Analysis

## Launching
From the project root, run `.venv\Scripts\python.exe .\main.py` for the
terminal menu. This menu launches algorithm demonstrations and has a separate
exit option (`0`). Start the website backend with
`.venv\Scripts\python.exe -m uvicorn intellibiz_backend.app:app --reload`,
then start the frontend in another terminal with `cd frontend` and
`npm run dev`.

The standalone Pygame visualizer is a separate application. From the project
root, run `.venv\Scripts\python.exe .\dsa_visualizer\main.py`. It uses the
Superstore data and has its own menu for Phase 1, Phase 2, Phase 3, and one
Phase 4 Dynamic Programming (0/1 Knapsack) demonstration. Dataset Input
steps through actual CSV records. Use a topic's Back button or Escape to return
to its graphical menu; use Exit or Escape there to close the visualizer.

These menu groups describe the project implementation; no official instructor
syllabus was found in the project files. The standalone GUI and website are not
the same application, and the Pygame window still requires visual verification
in a normal desktop session.

## Scope
This phase extends the existing IntelliBiz project by adding practical data-structure operations on the real Superstore dataset from `data/Sample - Superstore.csv`.

## Algorithms implemented

### Linear Search
- Purpose: scan every record until a matching field value is found.
- Typical use: search a specific Order ID, Product Name, or Customer ID.
- Time complexity: O(n)
- Best for: small or unsorted datasets.

### Binary Search
- Purpose: search a sorted list by repeatedly halving the search range.
- Requirement: the data must be sorted by the same field used for comparison.
- Time complexity: O(log n)
- Best for: frequent searches on sorted lists.
- Important: the original dataset is never changed; a sorted copy is created when needed.

### Merge Sort
- Purpose: divide records into halves, sort each half, and merge the results.
- Time complexity: O(n log n)
- Best for: stable sorting of business records without losing row fields.

### Quick Sort
- Purpose: partition records around a pivot and recursively sort the two sides.
- Average time complexity: O(n log n)
- Worst case: O(n^2)
- Best for: efficient in-memory sorting when a good pivot strategy is used.

### Priority Queue
- Purpose: process the most important eligible business records first.
- Priority used here: a selected numeric measure such as Sales, Profit, or urgency.
- Operations: add records, inspect the next record, and process highest-priority records first. The heap is only the queue's internal implementation; it is not a separate project topic or feature.

## Business value
- Search for a specific transaction.
- Rank transactions by Sales or Profit.
- Discover top-sales and top-profit records.
- Keep all calculations on data copies so the original CSV stays unchanged.

## Edge-case policy
- Empty or missing values are rejected explicitly with a clear error rather than being silently converted to zero.
- Invalid numeric fields are not silently altered.
- Sorting and search operate on copies so the source dataset remains unchanged.

## Viva questions
- Why is binary search not used on the original unsorted CSV records?
  Because the records must be in the same sorted order as the comparison key.
- Why not sort the dataset in place during analysis?
  To protect the original CSV and preserve the ability to compare results cleanly.
- Why can a single Order ID appear multiple times?
  Because each CSV row is a transaction, not a unique order.
