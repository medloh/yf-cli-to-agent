import json
from pathlib import Path

_FILE = Path(__file__).parent / "designs.json"


def load_all():
    """Returns {name: design_dict} for all saved designs."""
    if not _FILE.exists():
        return {}
    try:
        return json.loads(_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def save(design):
    """Save or overwrite a design by its 'name' key."""
    all_designs = load_all()
    all_designs[design["name"]] = design
    _FILE.write_text(json.dumps(all_designs, indent=2), encoding="utf-8")


def delete(name):
    all_designs = load_all()
    all_designs.pop(name, None)
    _FILE.write_text(json.dumps(all_designs, indent=2), encoding="utf-8")
