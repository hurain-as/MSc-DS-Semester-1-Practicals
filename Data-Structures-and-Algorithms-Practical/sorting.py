import math


class SortValidationError(ValueError):
    """Raised when a record cannot be sorted by the requested numeric field."""


def _coerce_numeric(value, field_name):
    if value is None or str(value).strip() == "":
        raise SortValidationError(f"Field '{field_name}' is missing or empty.")
    try:
        numeric_value = float(value)
    except (TypeError, ValueError) as error:
        raise SortValidationError(
            f"Field '{field_name}' must be numeric; received {value!r}."
        ) from error
    if not math.isfinite(numeric_value):
        raise SortValidationError(f"Field '{field_name}' must be finite.")
    return numeric_value


def _sorted_copy(records, field_name, reverse=False):
    copied_records = [dict(record) for record in records]
    if not copied_records:
        return copied_records
    for record in copied_records:
        _coerce_numeric(record.get(field_name), field_name)

    def key_function(record):
        return _coerce_numeric(record.get(field_name), field_name)

    # Stable bottom-up merge sort; used by binary-search preparation too.
    width = 1
    source = copied_records
    while width < len(source):
        target = []
        for start in range(0, len(source), width * 2):
            left = source[start : start + width]
            right = source[start + width : start + width * 2]
            i = j = 0
            while i < len(left) and j < len(right):
                a, b = key_function(left[i]), key_function(right[j])
                if (a >= b) if reverse else (a <= b):
                    target.append(left[i]); i += 1
                else:
                    target.append(right[j]); j += 1
            target.extend(left[i:]); target.extend(right[j:])
        source = target
        width *= 2
    return source


def merge_sort_records(records, field_name, reverse=False, trace=None):
    """Return a copy of the records sorted by the chosen numeric field."""
    copied_records = [dict(record) for record in records]
    for record in copied_records:
        _coerce_numeric(record.get(field_name), field_name)
    if len(copied_records) <= 1:
        return copied_records

    def merge(left, right):
        merged = []
        left_index = right_index = 0
        while left_index < len(left) and right_index < len(right):
            left_value = _coerce_numeric(left[left_index].get(field_name), field_name)
            right_value = _coerce_numeric(right[right_index].get(field_name), field_name)
            if reverse:
                if left_value >= right_value:
                    merged.append(left[left_index])
                    left_index += 1
                else:
                    merged.append(right[right_index])
                    right_index += 1
            else:
                if left_value <= right_value:
                    merged.append(left[left_index])
                    left_index += 1
                else:
                    merged.append(right[right_index])
                    right_index += 1

        merged.extend(left[left_index:])
        merged.extend(right[right_index:])
        return merged

    def merge_sort(items, start):
        if len(items) <= 1:
            return items
        middle = len(items) // 2
        left = merge_sort(items[:middle], start)
        right = merge_sort(items[middle:], start + middle)
        merged = merge(left, right)
        copied_records[start : start + len(merged)] = merged
        if trace is not None:
            trace(list(copied_records), start, start + len(merged) - 1)
        return merged

    return merge_sort(copied_records, 0)


def quick_sort_records(records, field_name, reverse=False, trace=None, pivot_value=None):
    """Return a copy of the records sorted using a safe in-place quick sort."""
    copied_records = [dict(record) for record in records]
    for record in copied_records:
        _coerce_numeric(record.get(field_name), field_name)
    if len(copied_records) <= 1:
        if pivot_value is not None and copied_records and _coerce_numeric(copied_records[0].get(field_name), field_name) != pivot_value:
            raise SortValidationError("Choose a Quick Sort pivot value that appears in the records being sorted.")
        return copied_records

    if pivot_value is not None and not any(
        _coerce_numeric(record.get(field_name), field_name) == pivot_value
        for record in copied_records
    ):
        raise SortValidationError("Choose a Quick Sort pivot value that appears in the records being sorted.")

    def partition(items, low, high, requested_pivot=None):
        middle = (low + high) // 2
        first = _coerce_numeric(items[low].get(field_name), field_name)
        center = _coerce_numeric(items[middle].get(field_name), field_name)
        last = _coerce_numeric(items[high].get(field_name), field_name)
        if requested_pivot is not None:
            selected_pivot = requested_pivot
        elif first < center:
            selected_pivot = center if center < last else (last if first < last else first)
        else:
            selected_pivot = first if first < last else (last if center < last else center)
        less = scan = low
        greater = high
        while scan <= greater:
            index = scan
            current_value = _coerce_numeric(items[index].get(field_name), field_name)
            if (current_value > selected_pivot) if reverse else (current_value < selected_pivot):
                items[less], items[scan] = items[scan], items[less]
                less += 1
                scan += 1
            elif (current_value < selected_pivot) if reverse else (current_value > selected_pivot):
                items[scan], items[greater] = items[greater], items[scan]
                greater -= 1
            else:
                scan += 1
            if trace is not None:
                trace(list(items), low, high, index, less, selected_pivot)
        if trace is not None:
            trace(list(items), low, high, greater, less, selected_pivot)
        return less, greater

    pending_partitions = [(0, len(copied_records) - 1, pivot_value)]
    while pending_partitions:
        low, high, requested_pivot = pending_partitions.pop()
        while low < high:
            equal_start, equal_end = partition(copied_records, low, high, requested_pivot)
            requested_pivot = None
            left_size = equal_start - low
            right_size = high - equal_end
            if left_size < right_size:
                if equal_end + 1 < high:
                    pending_partitions.append((equal_end + 1, high, None))
                high = equal_start - 1
            else:
                if low < equal_start - 1:
                    pending_partitions.append((low, equal_start - 1, None))
                low = equal_end + 1

    return copied_records


__all__ = [
    "SortValidationError",
    "merge_sort_records",
    "quick_sort_records",
    "_sorted_copy",
]
