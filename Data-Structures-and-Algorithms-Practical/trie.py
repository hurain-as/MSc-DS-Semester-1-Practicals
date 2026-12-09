"""Bounded case-insensitive prefix index for dataset search suggestions."""


class PrefixTrie:
    def __init__(self) -> None:
        self._root: dict[str, dict] = {}
        self._originals: dict[str, str] = {}

    def insert(self, value: str) -> bool:
        """Insert one label; return False when its casefolded form already exists."""
        display = str(value).strip()
        normalized = display.casefold()
        if not normalized or normalized in self._originals:
            return False
        node = self._root
        for character in normalized:
            node = node.setdefault(character, {})
        node[""] = normalized
        self._originals[normalized] = display
        return True

    def search(self, prefix: str, limit: int = 10) -> list[str]:
        if limit < 1:
            raise ValueError("Suggestion limit must be positive.")
        normalized = str(prefix).strip().casefold()
        node = self._root
        for character in normalized:
            node = node.get(character)
            if node is None:
                return []
        matches: list[str] = []
        stack = [node]
        while stack and len(matches) < limit:
            current = stack.pop()
            terminal = current.get("")
            if terminal is not None:
                matches.append(self._originals[terminal])
            # Reverse push gives deterministic ascending traversal when popped.
            stack.extend(current[key] for key in sorted(current.keys(), reverse=True) if key)
        return matches

    def __len__(self) -> int:
        return len(self._originals)
