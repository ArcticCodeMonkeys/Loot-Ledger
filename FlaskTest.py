from flask import Flask, render_template, request, jsonify
import sqlite3
import json
from item_model import Item
from typing import Any, Dict, List

app = Flask(__name__)


# Connect to SQLite database
def get_db_connection():
    conn = sqlite3.connect('items.db')
    conn.row_factory = sqlite3.Row  # So that we can access columns by name
    return conn


# Loader: read all items from DB and return a map name->Item
def load_items_map() -> Dict[str, Item]:
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT * FROM Items')
    rows = cur.fetchall()
    conn.close()

    items: Dict[str, Item] = {}
    # Determine which fields in Item are containers (we stored lists/dicts as JSON text)
    annotations = {f: Item.__dataclass_fields__[f].type for f in Item.__dataclass_fields__}

    for r in rows:
        d = dict(r)
        # Convert DB values back into python types according to annotation
        for k, v in list(d.items()):
            if v is None:
                continue
            ann = annotations.get(k)
            # If stored as text but annotation suggests list/dict/Any, try to json.loads
            if isinstance(v, str) and ann is not None:
                try:
                    origin = getattr(ann, '__origin__', None)
                    if origin in (list, dict) or 'List' in str(ann) or 'Dict' in str(ann) or ann is Any:
                        parsed = json.loads(v)
                        d[k] = parsed
                        continue
                except Exception:
                    # leave as string if not parseable
                    pass
            # If annotation is bool but DB stores int 0/1
            if ann is bool and isinstance(v, (int, float)):
                d[k] = bool(v)
            # Numeric casts
            if ann in (int, float) and not isinstance(v, (int, float)):
                try:
                    d[k] = ann(v)  # type: ignore
                except Exception:
                    pass

        # Build Item from dict (will use defaults for missing fields)
        try:
            item = Item.from_dict(d)
        except Exception:
            # Fallback: create simple Item with name
            item = Item(name=d.get('name', ''))
        if item.name:
            items[item.name] = item

    return items


# Keep a global in-memory map of items loaded from DB
ITEMS_MAP: Dict[str, Item] = load_items_map()


# Fetch column names from the Item dataclass (keeps UI consistent)
def get_column_names() -> List[str]:
    return Item.get_fields()

# Route for serving the front-end
@app.route("/")
def index():
    return render_template("index.html")

# Route for fetching available columns
@app.route("/get_columns", methods=["GET"])
def get_columns():
    columns = get_column_names()
    return jsonify(columns)

# Route for fetching items with sorting
@app.route("/get_items", methods=["GET"])
def get_items():
    # Use requested columns, defaulting to a small summary set
    columns = request.args.getlist('columns')
    if not columns:
        columns = ['name', 'rarity', 'value']

    # Build the response from in-memory ITEMS_MAP using Item objects
    out = []
    for item in ITEMS_MAP.values():
        d = item.to_dict()
        row = {c: d.get(c) for c in columns}
        out.append(row)

    return jsonify(out)

if __name__ == "__main__":
    app.run(debug=True)