from string_algorithms import casefold_text


def _normalise_value(value):
    if value is None:
        return None
    # bool is a subclass of int; keep it aligned with text from UI inputs.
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


def linear_search(data, target, field, find_all=False, return_stats=False, trace=None):
    if not data:
        result = [] if find_all else None
        return (result, 0) if return_stats else result

    target_value = _normalise_value(target)
    matches = []
    comparisons = 0

    for index, record in enumerate(data):
        comparisons += 1
        record_value = _normalise_value(record.get(field))
        matched = record_value == target_value
        if trace is not None:
            trace(index, record, matched, len(matches) + int(matched))
        if matched:
            matches.append(record)
            if not find_all:
                return (record, comparisons) if return_stats else record

    result = matches if find_all else None
    return (result, comparisons) if return_stats else result


def linear_search_all(data, target, field):
    return linear_search(data, target, field, find_all=True)
