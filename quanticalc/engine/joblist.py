"""My List (Dec 23): answers kept to copy or share together, e.g. every
quantity for one job. The desktop keeps them through the host's settings
store (calcunits.use_store); the web page keeps its own in the browser."""
import json

from . import calcunits

KEY = "calculators/my_list"
MAX = 100


def load():
    try:
        raw = calcunits._store[0](KEY) if calcunits._store else None
        items = json.loads(raw) if raw else []
        return [str(x) for x in items][-MAX:] if isinstance(items, list) \
            else []
    except Exception:                                     # noqa: BLE001
        return []


def save(items):
    try:
        if calcunits._store:
            calcunits._store[1](KEY, json.dumps(list(items)[-MAX:]))
            return True
    except Exception:                                     # noqa: BLE001
        pass
    return False


def add(text, title=""):
    """Add an answer; "added", "same" (it's already the last one) or
    "empty"."""
    text = str(text or "").strip()
    if not text:
        return "empty"
    if title and not text.startswith(title):
        text = f"{title} - {text}"
    items = load()
    if items and items[-1] == text:
        return "same"
    items.append(text)
    save(items)
    return "added"


def remove(i):
    items = load()
    if 0 <= i < len(items):
        del items[i]
        save(items)
    return items


def clear():
    save([])


def as_text(items=None):
    items = load() if items is None else items
    return "\n".join(f"{i}. {t}" for i, t in enumerate(items, 1))
