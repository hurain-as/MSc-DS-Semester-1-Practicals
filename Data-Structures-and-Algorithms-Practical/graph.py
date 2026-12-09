class Graph:
    def __init__(self, directed=False):
        self.graph = {}
        self.directed = directed

    def add_vertex(self, vertex):
        try:
            hash(vertex)
        except TypeError as error:
            raise ValueError("Graph nodes must be hashable values.") from error
        if vertex not in self.graph:
            self.graph[vertex] = []

    def add_edge(self, vertex1, vertex2):
        self.add_vertex(vertex1)
        self.add_vertex(vertex2)

        if vertex2 not in self.graph[vertex1]:
            self.graph[vertex1].append(vertex2)
        if not self.directed and vertex1 not in self.graph[vertex2]:
            self.graph[vertex2].append(vertex1)

    def display(self):
        print("\nBusiness Relationship Graph:")

        for vertex in self.graph:
            print(vertex, "->", self.graph[vertex])

    def bfs(self, start_vertex):
        if start_vertex not in self.graph:
            return []

        visited = set()
        queue = []
        head = 0

        visited.add(start_vertex)
        queue.append(start_vertex)

        result = []

        while head < len(queue):
            current = queue[head]
            head += 1
            result.append(current)

            for neighbour in self.graph[current]:
                if neighbour not in visited:
                    visited.add(neighbour)
                    queue.append(neighbour)

        return result

    def shortest_path(self, start_vertex, destination):
        """Unweighted fewest-edge path using BFS; empty when unreachable."""
        if start_vertex not in self.graph or destination not in self.graph:
            return []
        parents = {start_vertex: None}
        queue, head = [start_vertex], 0
        while head < len(queue):
            current = queue[head]
            head += 1
            if current == destination:
                break
            for neighbor in self.graph[current]:
                if neighbor not in parents:
                    parents[neighbor] = current
                    queue.append(neighbor)
        if destination not in parents:
            return []
        path = []
        current = destination
        while current is not None:
            path.append(current)
            current = parents[current]
        path.reverse()
        return path

    def connected_components(self):
        """Return connected groups in an undirected graph."""
        remaining = set(self.graph)
        components = []
        while remaining:
            start = next(iter(remaining))
            component = self.bfs(start)
            components.append(component)
            remaining.difference_update(component)
        return components

    def dfs(self, start_vertex, trace=None):
        """Return a depth-first traversal of the start vertex's component."""
        if start_vertex not in self.graph:
            return []

        visited = {start_vertex}
        result = [start_vertex]
        stack = [(start_vertex, iter(self.graph[start_vertex]))]
        if trace is not None:
            trace("visit", start_vertex, (start_vertex,), frozenset(visited))

        while stack:
            current, neighbours = stack[-1]
            for neighbour in neighbours:
                if neighbour not in visited:
                    visited.add(neighbour)
                    result.append(neighbour)
                    stack.append((neighbour, iter(self.graph[neighbour])))
                    if trace is not None:
                        trace("visit", neighbour, tuple(vertex for vertex, _ in stack), frozenset(visited))
                    break
            else:
                stack.pop()
                if trace is not None:
                    trace("backtrack", current, tuple(vertex for vertex, _ in stack), frozenset(visited))
        return result
