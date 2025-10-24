import sqlite3
import json
import os
from typing import Any, Dict, Union, get_origin, get_args
from item_model import Item


# Load JSON data from both files safely
with open('items.json', 'r', encoding='utf-8') as f:
    data_first = json.load(f)

with open('prices.json', 'r', encoding='utf-8') as f:
    data_second = json.load(f)

items_list = data_first.get('item', []) if isinstance(data_first, dict) else []
prices_list = data_second.get('item', []) if isinstance(data_second, dict) else []

# Build price map by name
values_map = {p.get('name'): p.get('value') for p in prices_list if isinstance(p, dict) and p.get('name')}

# Prepare DB and ensure table/columns exist. We'll preserve existing data and add missing columns.
db_path = 'items.db'
create_new_table = False
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Ensure Items table exists with at least name as primary key
cursor.execute("CREATE TABLE IF NOT EXISTS Items (\"name\" TEXT PRIMARY KEY);")

# Get existing columns and check if "name" is primary key
cursor.execute("PRAGMA table_info(Items)")
prag_rows = cursor.fetchall()
existing_columns = {row[1] for row in prag_rows}  # row[1] is column name
name_is_pk = any((row[1] == 'name' and row[5] > 0) for row in prag_rows)

# Determine desired columns from Item dataclass
prototype = Item()
field_names = list(Item.__dataclass_fields__.keys())

def sqlite_type_from_annotation(annotation: Any) -> str:
    """Derive a reasonable SQLite column type from a dataclass annotation.

    Rules (minimal):
    - bool -> INTEGER
    - int -> INTEGER
    - float -> REAL
    - str -> TEXT
    - list/dict/Any/complex/unions -> TEXT (stored as JSON/text)
    - Optional[T] (Union[T, None]) -> type of T
    - Union: if includes a single primitive (int/float/bool) + None -> that primitive
      otherwise default to TEXT to preserve data.
    """
    origin = get_origin(annotation)
    args = get_args(annotation)

    # Handle Optional / Union
    if origin is Union:
        # remove NoneType
        non_none = [a for a in args if a is not type(None)]
        if len(non_none) == 1:
            return sqlite_type_from_annotation(non_none[0])
        # mixed types (e.g., bool|str) -> TEXT
        return 'TEXT'

    # Direct mappings
    if annotation is bool:
        return 'INTEGER'
    if annotation is int:
        return 'INTEGER'
    if annotation is float:
        return 'REAL'
    if annotation is str:
        return 'TEXT'

    # Generic collections
    if origin in (list, dict) or annotation is Any:
        return 'TEXT'

    # Fallback: TEXT
    return 'TEXT'

def default_sql_literal_from_annotation(annotation: Any) -> str:
    """Return a SQL literal default for a given annotation type."""
    col_type = sqlite_type_from_annotation(annotation)
    if col_type == 'INTEGER':
        return '0'
    if col_type == 'REAL':
        return '0'
    # TEXT or others
    return "''"

# Add missing columns with type and default based on prototype values
for fname in field_names:
    if fname in existing_columns:
        continue
    annotation = Item.__dataclass_fields__[fname].type
    col_type = sqlite_type_from_annotation(annotation)
    default_lit = default_sql_literal_from_annotation(annotation)
    # Quote the column name safely with double quotes
    col_quoted = '"' + fname.replace('"', '""') + '"'
    alter_sql = f'ALTER TABLE Items ADD COLUMN {col_quoted} {col_type} DEFAULT {default_lit};'
    cursor.execute(alter_sql)

# Build upsert statement (only valid if name is PK or has UNIQUE constraint)
cols_quoted = [f'"{c.replace("\"", "\"\"")}"' for c in field_names]
cols_join = ', '.join(cols_quoted)
placeholders = ', '.join('?' for _ in field_names)
update_set = ', '.join(f'{c}=excluded.{c}' for c in cols_quoted if c != '"name"')
if name_is_pk:
    insert_sql = f'INSERT INTO Items ({cols_join}) VALUES ({placeholders}) ON CONFLICT("name") DO UPDATE SET {update_set};'
else:
    insert_sql = None
    # We'll attempt to create a unique index on name. If that fails (duplicates), fall back to update-then-insert per-row.
    try:
        cursor.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_items_name ON Items("name");')
        conn.commit()
        # If index creation succeeded and no duplicates, we can now use ON CONFLICT
        insert_sql = f'INSERT INTO Items ({cols_join}) VALUES ({placeholders}) ON CONFLICT("name") DO UPDATE SET {update_set};'
        name_is_pk = True
    except Exception:
        # leave insert_sql as None and we'll use row-wise update/insert
        insert_sql = None

import json as _json

# Helper to prepare a value for DB binding
def prepare_value(v: Any, annotation: Any) -> Any:
    """Prepare a python value for DB binding based on the field annotation.

    - Numbers remain numbers
    - Booleans become ints
    - Lists/dicts or Any/complex types -> JSON text
    - None -> None (SQL NULL)
    - Otherwise -> str
    """
    if v is None:
        return None
    origin = get_origin(annotation)
    # If annotated as int/float/bool
    if annotation is bool:
        return int(bool(v))
    if annotation is int:
        try:
            return int(v)
        except Exception:
            return None
    if annotation is float:
        try:
            return float(v)
        except Exception:
            return None

    # Optional / Union
    if origin is Union:
        non_none = [a for a in get_args(annotation) if a is not type(None)]
        if len(non_none) == 1:
            return prepare_value(v, non_none[0])
        # ambiguous union -> fall back to TEXT handling

    # Lists/dicts/Any -> JSON
    if origin in (list, dict) or annotation is Any:
        return _json.dumps(v, ensure_ascii=False)
    if annotation is list or annotation is dict:
        return _json.dumps(v, ensure_ascii=False)

    # otherwise string/text
    return str(v)

# Insert/upsert items
if insert_sql:
    # Fast path: DB supports ON CONFLICT(name)
    for raw in items_list:
        if not isinstance(raw, dict):
            continue
        name = raw.get('name')
        if not name:
            continue
        merged = dict(raw)
        if name in values_map:
            merged['value'] = values_map.get(name)
        item_obj = Item.from_dict(merged)
        row = item_obj.to_dict()
        values = [prepare_value(row.get(f), Item.__dataclass_fields__[f].type) for f in field_names]
        cursor.execute(insert_sql, values)
else:
    # Safe fallback: try UPDATE first; if no row updated, INSERT
    non_name_cols = [c for c in field_names if c != 'name']
    set_clause = ', '.join(f'"{c}"=?' for c in non_name_cols)
    update_sql = f'UPDATE Items SET {set_clause} WHERE "name"=?'
    insert_plain = f'INSERT INTO Items ({cols_join}) VALUES ({placeholders})'
    for raw in items_list:
        if not isinstance(raw, dict):
            continue
        name = raw.get('name')
        if not name:
            continue
        merged = dict(raw)
        if name in values_map:
            merged['value'] = values_map.get(name)
        item_obj = Item.from_dict(merged)
        row = item_obj.to_dict()
        # Prepare values for UPDATE (non-name cols) then name
        update_values = [prepare_value(row.get(c), Item.__dataclass_fields__[c].type) for c in non_name_cols] + [name]
        cursor.execute(update_sql, update_values)
        if cursor.rowcount == 0:
            # Insert full row
            values = [prepare_value(row.get(f), Item.__dataclass_fields__[f].type) for f in field_names]
            cursor.execute(insert_plain, values)

conn.commit()
conn.close()

print('Database created/updated successfully.')