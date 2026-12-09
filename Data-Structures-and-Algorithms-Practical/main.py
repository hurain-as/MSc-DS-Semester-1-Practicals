import traceback
from statistics import median
from time import perf_counter

from data import business_data
from linked_list import LinkedList
from stack import Stack, evaluate_expression, infix_to_postfix
from intellibiz_queue import Queue
from binary_tree import BinaryTree
from bst import BinarySearchTree
from graph import Graph
from optimization import knapsack_trace
from dataset_input import inspect_dataset_input
from phase3 import (
    run_binary_search_demo,
    run_business_analysis_demo,
    run_linear_search_demo,
    run_merge_sort_demo,
    run_priority_queue_demo,
)


def print_heading(title):
    print("\n" + "=" * 56)
    print(title)
    print("=" * 56)


def print_record(record):
    print(
        f"Order ID: {record['Order ID']} | "
        f"Product: {record['Product Name']} | Sales: {record['Sales']}"
    )


def run_dataset_input_demo():
    print_heading("PHASE 1 - DATASET INPUT AND HANDLING")
    summary = inspect_dataset_input()
    print(f"CSV source: {summary['filename']}")
    print(f"Loaded from: {summary['source']}")
    print(f"Transaction records loaded: {summary['record_count']:,}")
    print(f"Columns detected from the header: {summary['column_count']}")
    print("Column names:", ", ".join(summary["columns"]))
    print("\nFirst actual transaction record:")
    for name, value in summary["sample_records"][0].items():
        print(f"- {name}: {value}")
    print("\nThese parsed rows are the source for the project’s transaction search, sorting, and business analysis demonstrations.")
    return {}


def run_dynamic_programming_demo():
    items = []
    for index, record in enumerate(business_data):
        try:
            weight = int(round(float(record.get("Quantity"))))
            value = int(round(float(str(record.get("Sales")).replace(",", "").replace("$", ""))))
        except (TypeError, ValueError):
            continue
        if weight > 0 and value >= 0:
            items.append({"name": record.get("Product Name", f"Record {index + 1}"), "weight": weight, "value": value})
        if len(items) == 7:
            break
    result = knapsack_trace(items, 12)
    print_heading("PHASE 4 - DYNAMIC PROGRAMMING (0/1 KNAPSACK)")
    print("Actual Superstore rows: Quantity is weight; rounded Sales is value; capacity is 12.")
    print(f"Maximum value: ${result['value']:,}; selected records: {len(result['items'])}.")
    for item in result["items"]:
        print(f"- {item['name']} | quantity {item['weight']} | value ${item['value']:,}")
    return {}


def make_linked_list(records):
    linked_list = LinkedList()
    for record in records:
        linked_list.append(record)
    return linked_list


def read_topic_input(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        print("Input stream ended; returning to the main menu.")
        return ""


def pause_before_menu():
    try:
        input("\nPress Enter to return to the main menu...")
        return True
    except EOFError:
        print("\nInput stream ended. Exiting IntelliBiz.")
        return False
    except KeyboardInterrupt:
        print("\nInterrupted. Exiting IntelliBiz.")
        return False


def run_linked_list():
    print_heading("PHASE 1 - LINKED LIST")
    linked_list = make_linked_list(business_data)
    print(f"Loaded actual dataset transactions: {linked_list.count_iterative()}")
    print("First 5 transactions:")
    linked_list.display()

    order_id = read_topic_input("Order ID to search (blank to skip): ")
    if order_id:
        matches = linked_list.search_all(order_id, "Order ID")
        if matches:
            print(f"Found {len(matches)} transaction(s) with Order ID {order_id}.")
            print("First matching transaction:")
            print_record(matches[0])
        else:
            print(f"No transaction found for Order ID {order_id}.")
    else:
        print("Search skipped; no Order ID entered.")

    order_id = read_topic_input("Order ID to delete (blank to skip): ")
    if order_id:
        matches_before = len(linked_list.search_all(order_id, "Order ID"))
        if linked_list.delete(order_id, "Order ID"):
            remaining = len(linked_list.search_all(order_id, "Order ID"))
            print(
                "Deleted the first matching transaction only. "
                f"Matching transactions before: {matches_before}; after: {remaining}."
            )
            print(f"Transactions remaining in linked list: {linked_list.count_iterative()}")
        else:
            print(f"No transaction found for Order ID {order_id}; nothing was deleted.")
    else:
        print("Deletion skipped; no Order ID entered.")


def run_stack():
    print_heading("PHASE 1 - STACK")
    stack = Stack()
    order_ids = [record["Order ID"] for record in business_data[:3]]
    for order_id in order_ids:
        stack.push(order_id)
    print("Pushed actual Order IDs (bottom to top):")
    stack.display()
    print("Peek (top):", stack.peek())
    print("Pop:", stack.pop())
    print("Stack after pop:")
    stack.display()
    while not stack.is_empty():
        print("Pop:", stack.pop())
    print("Pop on empty stack:", stack.pop())
    print("Peek on empty stack:", stack.peek())


def run_infix_postfix():
    print_heading("PHASE 1 - INFIX TO POSTFIX")
    expression = read_topic_input("Enter an infix expression: ")
    try:
        print("Infix expression:", expression)
        postfix = infix_to_postfix(expression)
        print("Postfix expression:", postfix)
        return {"expression": expression, "postfix": postfix}
    except ValueError as error:
        print("Invalid expression:", error)
        return {"expression": expression, "error": str(error)}


def run_expression_evaluation():
    print_heading("PHASE 1 - STACK-BASED EXPRESSION EVALUATION")
    expression = read_topic_input("Numeric infix expression [2 + 3 * 4]: ") or "2 + 3 * 4"
    try:
        result = evaluate_expression(expression)
    except ValueError as error:
        print("Invalid expression:", error)
        return {"expression": expression, "error": str(error)}
    print("Infix expression:", expression)
    print("Result:", result)
    print("Operands and intermediate results are processed with a LIFO stack.")
    return {"expression": expression, "result": result}


def run_expression_handling():
    print_heading("PHASE 1 - EXPRESSION HANDLING")
    expression = read_topic_input("Enter an expression to convert: ")
    try:
        print("Expression:", expression)
        postfix = infix_to_postfix(expression)
        print("Postfix form:", postfix)
        print("The operator stack handles precedence and associativity.")
        return {"expression": expression, "postfix": postfix}
    except ValueError as error:
        print("Invalid expression:", error)
        return {"expression": expression, "error": str(error)}


def run_queue():
    print_heading("PHASE 1 - QUEUE")
    queue = Queue()
    order_ids = [record["Order ID"] for record in business_data[:4]]
    for order_id in order_ids:
        queue.enqueue(order_id)
    print("Enqueued actual Order IDs (front to rear):")
    queue.display()
    print("Front / peek:", queue.front())
    print("Dequeued in FIFO order:")
    while not queue.is_empty():
        print(queue.dequeue())
    print("Dequeue on empty queue:", queue.dequeue())
    print("Front on empty queue:", queue.front())


def run_recursion():
    print_heading("PHASE 1 - ITERATIVE VS RECURSIVE")
    sample_size = min(500, len(business_data))
    sample = make_linked_list(business_data[:sample_size])
    repetitions = 7
    iterative_times = []
    recursive_times = []
    iterative_count = recursive_count = 0
    for _ in range(repetitions):
        started = perf_counter()
        iterative_count = sample.count_iterative()
        iterative_times.append((perf_counter() - started) * 1000)

        started = perf_counter()
        recursive_count = sample.count_recursive(sample.head)
        recursive_times.append((perf_counter() - started) * 1000)

    print(f"Records compared in each run: {sample_size} actual dataset records")
    print(f"Repetitions per method: {repetitions}")
    print(f"Iterative count: {iterative_count}")
    print(f"Recursive count: {recursive_count}")
    print(f"Counts match: {iterative_count} == {recursive_count}")
    print(f"Iterative median: {median(iterative_times):.4f} ms")
    print(f"Recursive median: {median(recursive_times):.4f} ms")
    print("These are local microbenchmark timings, not a general performance claim.")
    print("The recursive sample is capped at 500 to stay below Python's recursion limit.")


def create_binary_tree():
    binary_tree = BinaryTree()
    binary_tree.create_tree(business_data)
    return binary_tree


def run_binary_tree():
    print_heading("PHASE 2 - BINARY TREE")
    binary_tree = create_binary_tree()
    print(f"Actual node count: {binary_tree.node_count}")
    print("Position-based placement: left child 2i+1; right child 2i+2.")
    print("First 5 actual records in CSV order:")
    for record in business_data[:5]:
        print_record(record)
    print("This generic position-based tree is not sorted by Sales.")


def run_traversal(traversal_name):
    print_heading(f"PHASE 2 - {traversal_name.upper()} TRAVERSAL")
    binary_tree = create_binary_tree()
    traversal = getattr(binary_tree, traversal_name)
    records = traversal(binary_tree.root)
    print(f"Traversal order: {traversal_name.upper()}")
    print(f"Total visited: {len(records)}")
    print("First 10 records in traversal order:")
    for record in records[:10]:
        print_record(record)


def run_bst():
    print_heading("PHASE 2 - BINARY SEARCH TREE")
    records_to_insert = business_data[:1000]
    bst = BinarySearchTree()
    for record in records_to_insert:
        bst.insert(record)

    ordered_records = bst.inorder()
    print(f"Actual records inserted in original CSV order: {bst.size}")
    print("Comparison key: numeric Sales; duplicates go to the right.")
    print("First 5 records in ascending Sales order:")
    for record in ordered_records[:5]:
        print_record(record)

    sales_input = read_topic_input("Sales value to search (numeric): ")
    if not sales_input:
        print("Search skipped; no Sales value entered.")
        return
    try:
        result = bst.search(sales_input)
    except ValueError as error:
        print("Invalid Sales search value:", error)
        return
    if result is None:
        print(f"No record found with Sales equal to {sales_input}.")
    else:
        print("Matching record:")
        print_record(result)


def create_graph():
    graph = Graph()
    for record in business_data:
        graph.add_edge(record["Category"], record["Region"])
    return graph


def run_graph():
    print_heading("PHASE 2 - GRAPH: ADJACENCY LIST")
    graph = create_graph()
    print(f"Vertices derived from dataset: {len(graph.graph)}")
    print("Undirected edges are unique Category-Region pairs from actual rows.")
    graph.display()


def run_bfs():
    print_heading("PHASE 2 - BREADTH-FIRST SEARCH (BFS)")
    graph = create_graph()
    start_vertex = "Technology"
    traversal = graph.bfs(start_vertex)
    if not traversal:
        print(f"Starting vertex {start_vertex!r} is not present in the dataset graph.")
        return
    print("Starting vertex:", start_vertex)
    print("BFS traversal order:", " -> ".join(traversal))
    print(f"Reachable graph vertices visited: {len(traversal)}")
    print("BFS visits reachable graph vertices, not transaction rows.")


LEGACY_TOPICS = {
    "23": run_dataset_input_demo,
    "1": run_linked_list,
    "2": run_stack,
    "3": run_expression_handling,
    "4": run_infix_postfix,
    "5": run_queue,
    "6": run_recursion,
    "7": run_binary_tree,
    "8": lambda: run_traversal("inorder"),
    "9": lambda: run_traversal("preorder"),
    "10": lambda: run_traversal("postorder"),
    "11": run_bst,
    "12": run_graph,
    "13": run_bfs,
    "14": run_linear_search_demo,
    "15": run_binary_search_demo,
    "16": run_merge_sort_demo,
    "18": run_priority_queue_demo,
    "19": run_business_analysis_demo,
    "20": run_expression_evaluation,
    "24": run_dynamic_programming_demo,
}

GRAPHICAL_TOPICS = {
    "1": (1, {}),
    "2": (2, {}),
    "3": (5, {}),
    "4": (5, {}),
    "5": (3, {}),
    "6": (4, {}),
    "7": (7, {}),
    "8": (8, {}),
    "9": (9, {}),
    "10": (10, {}),
    "11": (11, {}),
    "12": (12, {}),
    "13": (13, {}),
    "14": (15, {}),
    "15": (16, {}),
    "16": (17, {}),
    "18": (20, {}),
    "19": (30, {}),
    "20": (6, {}),
    "23": (31, {}),
    "24": (22, {}),
}


def launch_graphical_demonstration(choice, options=None):
    graphical_choice, default_options = GRAPHICAL_TOPICS[choice]
    visualization_options = default_options if options is None else options
    try:
        from dsa_visualizer.main import run_menu_choice
        import pygame

        pygame.init()
        pygame.display.init()
        print("Opening the graphical demonstration. Close the window or select Back to return.")
        run_menu_choice(graphical_choice, **visualization_options)
    except Exception as error:
        print(
            f"Graphical visualization failed for menu option {choice}: "
            f"{type(error).__name__}: {error}"
        )
        traceback.print_exc()
    finally:
        try:
            import pygame
            pygame.display.quit()
        except ImportError:
            pass


def print_legacy_menu():
    print_heading("INTELLIBIZ - BUSINESS DATA ANALYSIS PLATFORM")
    print(f"Dataset transactions loaded: {len(business_data)}")
    print("\nPHASE 1")
    print("1. Linked List")
    print("2. Stack")
    print("3. Expression Handling")
    print("4. Infix to Postfix")
    print("5. Queue")
    print("6. Iterative vs Recursive (timed comparison)")
    print("23. Dataset Input and Handling")
    print("\nPHASE 2")
    print("7. Binary Tree")
    print("8. Inorder Traversal")
    print("9. Preorder Traversal")
    print("10. Postorder Traversal")
    print("11. Binary Search Tree")
    print("12. Graph - Adjacency List")
    print("13. Breadth-First Search (BFS)")
    print("\nPHASE 3")
    print("14. Linear Search")
    print("15. Binary Search")
    print("16. Merge Sort")
    print("18. Priority Queue - highest-priority transaction first")
    print("19. Business Analysis Integration (full ranking + priority review + statistics)")
    print("\nPHASE 1 - ADDITIONAL REQUIRED TOPIC")
    print("20. Stack-Based Expression Evaluation")
    print("\nPHASE 4 - OPTIMIZATION")
    print("24. Dynamic Programming - 0/1 Knapsack")
    print("\n0. Exit")


def run_legacy_menu():
    while True:
        print_legacy_menu()
        try:
            choice = input("\nEnter your choice: ").strip()
        except EOFError:
            print("\nInput stream ended. Exiting IntelliBiz.")
            break
        except KeyboardInterrupt:
            print("\nInterrupted. Exiting IntelliBiz.")
            break

        if choice == "0":
            print("Exiting IntelliBiz.")
            break
        operation = LEGACY_TOPICS.get(choice)
        if operation is None:
            print("Invalid menu choice. Enter a listed number or 0 to exit.")
            continue
        try:
            visualization_options = operation()
            launch_graphical_demonstration(choice, visualization_options)
        except KeyboardInterrupt:
            print("\nOperation interrupted; returning to the main menu.")
        except Exception:
            traceback.print_exc()
        if not pause_before_menu():
            break


def main():
    run_legacy_menu()


if __name__ == "__main__":
    main()
