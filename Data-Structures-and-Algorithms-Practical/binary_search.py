from string_algorithms import casefold_text


def _normalise_value(value):
    if value is None:
        return None
    # bool is a subclass of int, but website search inputs arrive as text
    # ("true"/"false"). Normalize both sides to the same textual value.
    if isinstance(value, bool):
        return str(value).casefold()
    if isinstance(value, (int, float)):
        return float(value)
    text = casefold_text(value)
    if text is None:
        return None
    try:
        return float(text)
    except ValueError:
        return text


def sort_for_binary_search(data, field):
    """Return a stable, hand-merged copy ordered by a field (missing values first)."""
    source = [dict(row) for row in data]
    kinds = {type(value) for row in source
             if (value := _normalise_value(row.get(field))) is not None}
    if len(kinds) > 1:
        raise ValueError("Binary search needs one consistently ordered value type.")
    width = 1
    while width < len(source):
        merged = []
        for start in range(0, len(source), width * 2):
            left = source[start:start + width]
            right = source[start + width:start + width * 2]
            i = j = 0
            while i < len(left) and j < len(right):
                a, b = _normalise_value(left[i].get(field)), _normalise_value(right[j].get(field))
                # Missing values sort before populated values, matching the search rule.
                if a is None or (b is not None and a <= b):
                    merged.append(left[i]); i += 1
                else:
                    merged.append(right[j]); j += 1
            merged.extend(left[i:]); merged.extend(right[j:])
        source = merged
        width *= 2
    return source


def sort_record_indices_for_binary_search(data, field):
    """Return stable source-row indices ordered by a field for reusable lookup."""
    kinds = {
        type(value)
        for row in data
        if (value := _normalise_value(row.get(field))) is not None
    }
    if len(kinds) > 1:
        raise ValueError("Binary search needs one consistently ordered value type.")
    return sorted(
        range(len(data)),
        key=lambda index: (
            _normalise_value(data[index].get(field)) is not None,
            _normalise_value(data[index].get(field)),
        ),
    )


def binary_search(data, target, field, find_all=False, return_stats=False, trace=None, validate_sorted=True):
    if not data:
        result = [] if find_all else None
        return (result, 0) if return_stats else result

    target_value = _normalise_value(target)
    if validate_sorted:
        previous = None
        have_previous = False
        for row in data:
            current = _normalise_value(row.get(field))
            if have_previous:
                try:
                    if previous is None:
                        # Missing keys stay together at the beginning.
                        pass
                    elif current is None or previous > current:
                        raise ValueError("Binary search input must be sorted in ascending order by the selected field.")
                except TypeError as error:
                    raise ValueError("Binary search values must have one consistently ordered type.") from error
            previous, have_previous = current, True
    low = 0
    high = len(data) - 1
    comparisons = 0

    while low <= high:
        comparisons += 1
        mid = (low + high) // 2
        current_value = _normalise_value(data[mid].get(field))

        if current_value == target_value:
            if trace is not None:
                trace(low, high, mid, True)
            if find_all:
                matches = []
                left = mid
                right = mid
                while left >= 0 and _normalise_value(data[left].get(field)) == target_value:
                    left -= 1
                while right < len(data) and _normalise_value(data[right].get(field)) == target_value:
                    right += 1
                for index in range(left + 1, right):
                    matches.append(data[index])
                return (matches, comparisons) if return_stats else matches
            return (data[mid], comparisons) if return_stats else data[mid]

        if trace is not None:
            trace(low, high, mid, False)
        if current_value is None:
            high = mid - 1
        elif current_value < target_value:
            low = mid + 1
        else:
            high = mid - 1

    result = [] if find_all else None
    return (result, comparisons) if return_stats else result


def binary_search_all(data, target, field):
    return binary_search(data, target, field, find_all=True)
