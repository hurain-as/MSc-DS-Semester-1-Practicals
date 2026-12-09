import math


class BSTNode:
    def __init__(self, business):
        self.business = business
        self.left = None
        self.right = None


class BinarySearchTree:
    def __init__(self, key_field="Sales"):
        self.root = None
        self.size = 0
        self.key_field = key_field

    def insert(self, business):
        try:
            new_sales = float(business[self.key_field])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"Each BST record must contain numeric {self.key_field!r}.") from error
        if not math.isfinite(new_sales):
            raise ValueError(f"{self.key_field!r} must be a finite number.")

        new_node = BSTNode(business)

        if self.root is None:
            self.root = new_node
            self.size += 1
            return

        current = self.root

        while True:
            current_sales = float(current.business[self.key_field])

            if new_sales < current_sales:
                if current.left is None:
                    current.left = new_node
                    self.size += 1
                    return

                current = current.left

            else:
                if current.right is None:
                    current.right = new_node
                    self.size += 1
                    return

                current = current.right

    def search(self, sales):
        try:
            sales = float(sales)
        except (TypeError, ValueError) as error:
            raise ValueError(f"Search {self.key_field!r} must be numeric.") from error
        if not math.isfinite(sales):
            raise ValueError(f"Search {self.key_field!r} must be a finite number.")

        current = self.root

        while current is not None:
            current_sales = float(current.business[self.key_field])

            if sales == current_sales:
                return current.business

            elif sales < current_sales:
                current = current.left

            else:
                current = current.right

        return None

    def inorder(self, node=None):
        if node is None:
            node = self.root
        result = []
        stack = []
        current = node
        while current is not None or stack:
            while current is not None:
                stack.append(current)
                current = current.left
            current = stack.pop()
            result.append(current.business)
            current = current.right
        return result

    def preorder(self, node=None):
        """Visit the current price pivot before its lower and higher branches."""
        if node is None:
            node = self.root
        result, stack = [], [node] if node is not None else []
        while stack:
            current = stack.pop()
            result.append(current.business)
            if current.right is not None:
                stack.append(current.right)
            if current.left is not None:
                stack.append(current.left)
        return result

    def postorder(self, node=None):
        """Visit lower and higher price branches before each price pivot."""
        if node is None:
            node = self.root
        if node is None:
            return []
        result, stack = [], [(node, False)]
        while stack:
            current, visited = stack.pop()
            if visited:
                result.append(current.business)
                continue
            stack.append((current, True))
            if current.right is not None:
                stack.append((current.right, False))
            if current.left is not None:
                stack.append((current.left, False))
        return result

    def range_query(self, low, high):
        """Return records whose numeric keys are in the inclusive range."""
        low, high = self._number(low), self._number(high)
        if low > high:
            raise ValueError("Range lower bound must not exceed upper bound.")
        result, stack = [], []
        node = self.root
        while node is not None or stack:
            while node is not None:
                value = float(node.business[self.key_field])
                if value < low:
                    # Values below the range and their left subtrees cannot
                    # match; continue directly to the only possible branch.
                    node = node.right
                else:
                    stack.append(node)
                    node = node.left
            if not stack:
                break
            node = stack.pop()
            value = float(node.business[self.key_field])
            if low <= value <= high:
                result.append(node.business)
            node = node.right if value <= high else None
        return result

    @staticmethod
    def _number(value):
        try:
            result = float(value)
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError("BST key must be numeric and finite.") from error
        if not math.isfinite(result):
            raise ValueError("BST key must be numeric and finite.")
        return result

    def minimum(self):
        node = self.root
        if node is None:
            return None
        while node.left:
            node = node.left
        return node.business

    def maximum(self):
        node = self.root
        if node is None:
            return None
        while node.right:
            node = node.right
        return node.business

    def height(self):
        """Return edge height; empty tree is -1, a single node is 0."""
        if self.root is None:
            return -1
        height, queue = -1, [self.root]
        start = 0
        while start < len(queue):
            level_end = len(queue)
            while start < level_end:
                node = queue[start]
                start += 1
                if node.left:
                    queue.append(node.left)
                if node.right:
                    queue.append(node.right)
            height += 1
        return height

    def delete(self, key):
        key = self._number(key)
        parent, node = None, self.root
        while node is not None and float(node.business[self.key_field]) != key:
            parent = node
            node = node.left if key < float(node.business[self.key_field]) else node.right
        if node is None:
            return None
        removed = node.business
        if node.left and node.right:
            successor_parent, successor = node, node.right
            while successor.left:
                successor_parent, successor = successor, successor.left
            node.business = successor.business
            parent, node = successor_parent, successor
        child = node.left if node.left else node.right
        if parent is None:
            self.root = child
        elif parent.left is node:
            parent.left = child
        else:
            parent.right = child
        self.size -= 1
        return removed

