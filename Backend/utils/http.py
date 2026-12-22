from flask import request


def json_body():
    """The request's JSON object, or {} when the body is missing or not JSON.

    Routes then answer with their own 400 instead of crashing on None.get().
    """
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def as_int(value, minimum=None):
    """value as an int, or None when it is not a whole number (or below minimum)."""
    if isinstance(value, bool):
        return None
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    if minimum is not None and number < minimum:
        return None
    return number


def page_args(default_per_page=None, max_per_page=100):
    """(page, per_page) from the query string, or None when either is invalid.

    per_page None means "everything", which keeps old callers unchanged.
    """
    page = as_int(request.args.get('page', 1), minimum=1)
    raw_per_page = request.args.get('per_page')
    per_page = default_per_page if raw_per_page is None else as_int(raw_per_page, minimum=1)
    if page is None or (raw_per_page is not None and per_page is None):
        return None
    if per_page is not None:
        per_page = min(per_page, max_per_page)
    return page, per_page


def paginate(query, page, per_page):
    """(rows, total) for a SQLAlchemy query, sliced only when per_page is set."""
    total = query.order_by(None).count()
    if per_page is not None:
        query = query.offset((page - 1) * per_page).limit(per_page)
    return query.all(), total
