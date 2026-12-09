"""Bounded 0/1 budget selection and traceable knapsack demonstration."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _finite_decimal(value):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return number if number.is_finite() else None


def _to_cents(value):
    try:
        return int(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) * 100)
    except InvalidOperation:
        return None


def dataset_knapsack(rows, cost_field, value_field, budget, item_limit=100):
    """Select unique source rows under a cents-scaled capacity using 0/1 DP."""
    budget_value = _finite_decimal(budget)
    if budget_value is None or budget_value < 0:
        raise ValueError("Budget must be a finite, non-negative amount.")
    capacity = _to_cents(budget_value)
    if capacity is None or capacity > 100_000:
        raise ValueError("Budget is limited to 1,000 units per plan.")
    if not isinstance(item_limit, int) or not 1 <= item_limit <= 100:
        raise ValueError("Eligible row limit must be between 1 and 100.")

    candidates = []
    eligible_count = 0
    skipped_count = 0
    omitted_count = 0
    for source_index, record in enumerate(rows):
        cost = _finite_decimal(record.get(cost_field))
        value = _finite_decimal(record.get(value_field))
        if cost is None or value is None or cost < 0 or value < 0:
            skipped_count += 1
            continue
        weight = _to_cents(cost)
        worth = _to_cents(value)
        if weight is None or worth is None:
            skipped_count += 1
            continue
        if weight > capacity:
            skipped_count += 1
            continue
        eligible_count += 1
        if len(candidates) >= item_limit:
            omitted_count += 1
            continue
        candidates.append({
            "source_index": source_index,
            "record": record,
            "cost": cost,
            "value": value,
            "weight": weight,
            "worth": worth,
        })

    if len(candidates) * (capacity + 1) > 10_100_000:
        raise ValueError("This combination is too large to calculate safely. Reduce the budget or eligible row limit.")

    # Descending capacity updates enforce 0/1 selection. Keep one byte of
    # selection-reconstruction state per item/capacity instead of a large Python int table.
    best = [0] * (capacity + 1)
    decisions = []
    for item in candidates:
        chosen_at_capacity = bytearray(capacity + 1)
        weight, worth = item["weight"], item["worth"]
        for available in range(capacity, weight - 1, -1):
            with_item = worth + best[available - weight]
            if with_item > best[available]:
                best[available] = with_item
                chosen_at_capacity[available] = 1
        decisions.append(chosen_at_capacity)

    selected = []
    remaining = capacity
    for item_index in range(len(candidates) - 1, -1, -1):
        if decisions[item_index][remaining]:
            item = candidates[item_index]
            selected.append(item)
            remaining -= item["weight"]
    selected.reverse()

    total_cost = sum((Decimal(item["weight"]) for item in selected), 0) / 100
    total_value = sum((Decimal(item["worth"]) for item in selected), 0) / 100
    shown_items = min(20, len(candidates))
    shown_capacity = min(100, capacity)
    # The returned table is an intentionally bounded preview of the DP states.
    display_table = [[0] * (shown_capacity + 1)]
    for item in candidates[:shown_items]:
        previous = display_table[-1]
        current = previous.copy()
        for available in range(item["weight"], shown_capacity + 1):
            current[available] = max(previous[available], item["worth"] + previous[available - item["weight"]])
        display_table.append(current)
    return {
        "cost_field": cost_field,
        "value_field": value_field,
        "budget": float(Decimal(capacity) / 100),
        "selected_records": [
            {
                "source_index": item["source_index"],
                "record": item["record"],
                "cost": float(Decimal(item["weight"]) / 100),
                "value": float(Decimal(item["worth"]) / 100),
            }
            for item in selected
        ],
        "selected_count": len(selected),
        "total_cost": float(total_cost),
        "total_value": float(total_value),
        "eligible_count": eligible_count,
        "candidate_count": len(candidates),
        "omitted_count": omitted_count,
        "candidates_truncated": omitted_count > 0,
        "skipped_count": skipped_count,
        "cost_scaling": "Costs, values and budget are rounded half-up to integer hundredths for selection; totals use the original eligible values.",
        "dp_table": [[cell / 100 for cell in row] for row in display_table],
        "dp_table_truncated": shown_items < len(candidates) or shown_capacity < capacity,
    }


def knapsack_trace(items, capacity):
    """Return a 0/1 knapsack optimum and the state updates for the demo screen."""
    if not isinstance(capacity, int) or capacity < 0:
        raise ValueError("Capacity must be a non-negative integer.")
    normalized = []
    for item in items:
        weight, value = item.get("weight"), item.get("value")
        if not isinstance(weight, int) or weight <= 0:
            raise ValueError("Each item weight must be a positive integer.")
        if not isinstance(value, int) or value < 0:
            raise ValueError("Each item value must be a non-negative integer.")
        normalized.append({**item, "weight": weight, "value": value})

    table = [[0] * (capacity + 1) for _ in range(len(normalized) + 1)]
    steps = []
    for row, item in enumerate(normalized, 1):
        for limit in range(capacity + 1):
            excluded = table[row - 1][limit]
            included = (
                table[row - 1][limit - item["weight"]] + item["value"]
                if item["weight"] <= limit else 0
            )
            table[row][limit] = max(excluded, included)
            steps.append({
                "item_index": row - 1,
                "capacity": limit,
                "included": item["weight"] <= limit,
                "excluded_value": excluded,
                "included_value": included if item["weight"] <= limit else None,
                "chosen_value": table[row][limit],
                "row": tuple(table[row]),
            })

    chosen = []
    remaining = capacity
    for row in range(len(normalized), 0, -1):
        if table[row][remaining] != table[row - 1][remaining]:
            item = normalized[row - 1]
            chosen.append(item)
            remaining -= item["weight"]
    chosen.reverse()
    return {"value": table[-1][capacity], "items": chosen, "table": table, "steps": steps}
