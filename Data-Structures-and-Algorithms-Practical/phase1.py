"""Shared Phase 1 calculations used by the API, terminal, and explain mode."""

from decimal import Decimal, InvalidOperation, localcontext
from math import isfinite
from time import perf_counter


def _finite_decimal(value, field_name):
    if value is None or isinstance(value, bool) or str(value).strip() == "":
        return None
    try:
        number = float(value)
        if not isfinite(number):
            return None
        return Decimal(str(value))
    except (TypeError, ValueError, OverflowError, InvalidOperation):
        return None


def compare_iterative_recursive(rows, field_name):
    """Compare total/count/average using a loop and logarithmic-depth recursion."""
    values = []
    for index, row in enumerate(rows):
        number = _finite_decimal(row.get(field_name), field_name)
        if number is not None:
            values.append(number)

    with localcontext() as context:
        context.prec = 50
        started = perf_counter()
        iterative_total = sum(values, Decimal(0))
        iterative_ms = (perf_counter() - started) * 1000

        def divide_and_sum(start, end):
            if start >= end:
                return Decimal(0)
            if end - start == 1:
                return values[start]
            middle = (start + end) // 2
            return divide_and_sum(start, middle) + divide_and_sum(middle, end)

        started = perf_counter()
        recursive_total = divide_and_sum(0, len(values))
        recursive_ms = (perf_counter() - started) * 1000
        count = len(values)
        iterative_average = iterative_total / count if count else None
        recursive_average = recursive_total / count if count else None

    return {
        "field": field_name,
        "valid_count": len(values),
        "skipped_count": len(rows) - len(values),
        "iterative": {
            "total": float(iterative_total),
            "average": float(iterative_average) if iterative_average is not None else None,
            "time_ms": iterative_ms,
        },
        "recursive": {
            "total": float(recursive_total),
            "average": float(recursive_average) if recursive_average is not None else None,
            "time_ms": recursive_ms,
        },
        "matches": iterative_total == recursive_total and iterative_average == recursive_average,
        "complexity": {
            "time": "O(n) for both methods",
            "iterative_space": "O(1) beyond the validated values",
            "recursive_space": "O(log n) call frames via divide-and-conquer",
        },
    }
