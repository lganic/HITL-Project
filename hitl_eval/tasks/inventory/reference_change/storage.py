"""JSON persistence: {"stock": {SKU: qty}, "history": {SKU: [[action, qty], ...]}}.

Files written before the history change (a flat {SKU: qty} mapping) still load.
"""
import json
import os
import tempfile


def load(path):
    if not os.path.exists(path):
        return {}, {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read inventory file {path}: {exc}") from exc
    if isinstance(data, dict) and set(data) == {"stock", "history"}:
        stock, history = data["stock"], data["history"]
    else:
        stock, history = data, {}
    if not isinstance(stock, dict) or not all(isinstance(k, str) and type(v) is int and v >= 0 for k, v in stock.items()):
        raise ValueError(f"inventory file {path} has an unexpected format")
    return stock, {sku: [tuple(entry) for entry in entries] for sku, entries in history.items()}


def save(path, stock, history):
    directory = os.path.dirname(os.path.abspath(path))
    fd, temp = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"stock": stock, "history": history}, f, indent=2, sort_keys=True)
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise
