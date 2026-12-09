"""Hand-written max heap for business rankings and priority queues."""

import math


class BusinessPriorityQueue:
    """Max-heap ordered by a numeric field; equal priorities remain FIFO."""

    def __init__(self, records=None, field_name="Sales"):
        self.field_name = field_name
        self._heap = []
        self._counter = 0
        for record in records or ():
            self.insert(record)

    def _priority(self, record):
        raw = record.get(self.field_name)
        try:
            value = float(raw)
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError(f"Field {self.field_name!r} must be numeric.") from error
        if not math.isfinite(value):
            raise ValueError(f"Field {self.field_name!r} must be finite.")
        return value

    @staticmethod
    def _higher(left, right):
        return left[0] > right[0] or (left[0] == right[0] and left[1] < right[1])

    def insert(self, record):
        node = (self._priority(record), self._counter, dict(record))
        self._counter += 1
        self._heap.append(node)
        child = len(self._heap) - 1
        while child:
            parent = (child - 1) // 2
            if not self._higher(self._heap[child], self._heap[parent]):
                break
            self._heap[child], self._heap[parent] = self._heap[parent], self._heap[child]
            child = parent

    def peek(self):
        return dict(self._heap[0][2]) if self._heap else None

    def pop(self):
        if not self._heap:
            return None
        root = self._heap[0]
        last = self._heap.pop()
        if self._heap:
            self._heap[0] = last
            parent = 0
            while True:
                left, right = parent * 2 + 1, parent * 2 + 2
                best = parent
                if left < len(self._heap) and self._higher(self._heap[left], self._heap[best]):
                    best = left
                if right < len(self._heap) and self._higher(self._heap[right], self._heap[best]):
                    best = right
                if best == parent:
                    break
                self._heap[parent], self._heap[best] = self._heap[best], self._heap[parent]
                parent = best
        return dict(root[2])

    def top_k(self, k):
        if k <= 0:
            return []
        clone = BusinessPriorityQueue(field_name=self.field_name)
        clone._heap = [(p, n, dict(row)) for p, n, row in self._heap]
        clone._counter = self._counter
        result = []
        for _ in range(min(k, len(clone))):
            result.append(clone.pop())
        return result

    def heap_array(self):
        return [dict(row) for _, _, row in self._heap]

    def is_valid_heap(self):
        for child in range(1, len(self._heap)):
            if self._higher(self._heap[child], self._heap[(child - 1) // 2]):
                return False
        return True

    def __len__(self):
        return len(self._heap)

    def __bool__(self):
        return bool(self._heap)

    def __iter__(self):
        return iter(self.top_k(len(self._heap)))


__all__ = ["BusinessPriorityQueue"]
