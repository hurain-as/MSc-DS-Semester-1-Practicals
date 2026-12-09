class Queue:
    """Hand-built FIFO queue with an advancing front index (amortized O(1))."""
    def __init__(self):
        self.items = []
        self._head = 0

    def enqueue(self, item):
        self.items.append(item)

    def dequeue(self):
        if not self.is_empty():
            item = self.items[self._head]
            self._head += 1
            # Drop consumed storage occasionally without shifting on each pop.
            if self._head >= 64 and self._head * 2 >= len(self.items):
                self.items = self.items[self._head:]
                self._head = 0
            return item

        return None

    def front(self):
        if not self.is_empty():
            return self.items[self._head]

        return None

    def is_empty(self):
        return self._head >= len(self.items)

    def __len__(self):
        return len(self.items) - self._head

    def __iter__(self):
        return iter(self.items[self._head:])

    def display(self):
        print(self.items)
    
