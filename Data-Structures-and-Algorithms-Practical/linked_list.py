class Node:
    def __init__(self, data):
        self.data = data
        self.next = None


class LinkedList:
    def __init__(self):
        self.head = None
        self.tail = None

    def append(self, data):
        new_node = Node(data)
        if self.head is None:
            self.head = new_node
            self.tail = new_node
            return
        self.tail.next = new_node
        self.tail = new_node

    def search_by_id(self, dataset_id):
        """Find a stored dataset by its metadata ID for the API registry."""
        current = self.head
        while current is not None:
            metadata = getattr(current.data, "metadata", None)
            if getattr(metadata, "dataset_id", None) == dataset_id:
                return current.data
            current = current.next
        return None

    def unlink_by_id(self, dataset_id):
        """Unlink the first stored dataset with this ID, preserving the tail."""
        previous = None
        current = self.head
        while current is not None:
            metadata = getattr(current.data, "metadata", None)
            if getattr(metadata, "dataset_id", None) == dataset_id:
                if previous is None:
                    self.head = current.next
                else:
                    previous.next = current.next
                if current is self.tail:
                    self.tail = previous
                return current.data
            previous, current = current, current.next
        return None

    def display(self, limit=5):
        current = self.head
        displayed = 0
        while current is not None and displayed < limit:
            record = current.data
            print(
                record["Order ID"],
                "-",
                record["Product Name"],
                "- Sales:",
                record["Sales"],
            )
            current = current.next
            displayed += 1

    def search(self, value, field="Order ID"):
        current = self.head
        while current is not None:
            if current.data.get(field) == value:
                return current.data
            current = current.next
        return None

    def search_all(self, value, field="Order ID"):
        matches = []
        current = self.head
        while current is not None:
            if current.data.get(field) == value:
                matches.append(current.data)
            current = current.next
        return matches

    def delete(self, value, field="Order ID"):
        """Delete only the first transaction matching the selected field."""
        if self.head is None:
            return False

        if self.head.data.get(field) == value:
            self.head = self.head.next
            if self.head is None:
                self.tail = None
            return True

        previous = self.head
        current = self.head.next
        while current is not None:
            if current.data.get(field) == value:
                previous.next = current.next
                if current is self.tail:
                    self.tail = previous
                return True
            previous = current
            current = current.next
        return False

    def count_iterative(self):
        count = 0
        current = self.head
        while current is not None:
            count += 1
            current = current.next
        return count

    def count_recursive(self, node, trace=None, depth=0):
        if trace is not None:
            trace(node, depth, "call", None)
        if node is None:
            if trace is not None:
                trace(node, depth, "return", 0)
            return 0
        count = 1 + self.count_recursive(node.next, trace, depth + 1)
        if trace is not None:
            trace(node, depth, "return", count)
        return count

    def remove_duplicates_by_key(self, key_function):
        """Keep the first node for each key and unlink later duplicates in O(n)."""
        seen = set()
        removed = 0
        previous = None
        current = self.head
        while current is not None:
            key = key_function(current.data)
            if key in seen:
                removed += 1
                if previous is None:
                    self.head = current.next
                else:
                    previous.next = current.next
                if current is self.tail:
                    self.tail = previous
                current = current.next
                continue
            seen.add(key)
            previous = current
            current = current.next
        return removed

    def to_list(self):
        """Copy the linked values to a Python list for API serialization."""
        values = []
        current = self.head
        while current is not None:
            values.append(current.data)
            current = current.next
        return values
