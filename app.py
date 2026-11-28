"""Non-cap asset tracker: a JSON API over the items and item_moves tables.

Rules (from NOTES.md):
- A move takes the whole lot.
- Location only changes through a move, so history can't be skipped.
- New items start as "needs review" until someone verifies the count.
- Changing an item's quantity sets its status back to "needs review".
"""
from datetime import date
from decimal import Decimal

import psycopg
from flask import Flask, jsonify, request
from psycopg import sql

import db

ITEM_TYPES = (
    "Mats & Timber",
    "Pipe",
    "Fittings & Valves",
    "Steel",
    "Shoring & Trench",
    "Forms & Concrete Accessories",
    "Rigging",
    "Traffic & Safety",
    "Electrical & Cable",
    "Tools & Small Equipment",
    "Parts & Consumables",
    "Scrap",
    "Other",
)
STATUSES = ("needs review", "verified")

# Fields a client may send when creating an item. "status" is handled separately.
CREATE_FIELDS = {
    "name", "item_type", "dimensions", "quantity", "unit_value", "location",
    "assigned_job", "photo_url", "latitude", "longitude", "demob_date",
}
REQUIRED_ON_CREATE = ("name", "item_type", "quantity", "unit_value", "location")
# PATCH may change everything except location (that only changes through a move).
PATCH_FIELDS = (CREATE_FIELDS - {"location"}) | {"status"}
MOVE_FIELDS = {"to_location", "moved_by", "note"}

MAX_QUANTITY = 2_147_483_647          # PostgreSQL INTEGER
MAX_UNIT_VALUE = Decimal("9999999999.99")  # NUMERIC(12, 2)

ITEM_COLUMNS = """
    id, name, item_type, dimensions, quantity, unit_value,
    quantity * unit_value AS total_value, location, assigned_job, status,
    photo_url, latitude, longitude, demob_date, last_updated
"""
MOVE_COLUMNS = """
    id, item_id, quantity_moved, from_location, to_location, moved_by, moved_at, note
"""

# Fail fast: refuse to start without DATABASE_URL.
db.get_database_url()

app = Flask(__name__)


# ---------- errors ----------

class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def bad_request(message):
    return ApiError(400, message)


def not_found(item_id):
    return ApiError(404, f"Item {item_id} not found")


@app.errorhandler(ApiError)
def handle_api_error(err):
    return jsonify(error=err.message), err.status


@app.errorhandler(psycopg.errors.IntegrityError)
def handle_integrity_error(err):
    # Backstop for anything the validation below didn't catch (e.g. a CHECK constraint).
    return jsonify(error=f"Rejected by the database: {err.diag.message_primary}"), 400


@app.errorhandler(404)
def handle_404(_err):
    return jsonify(error="Not found"), 404


@app.errorhandler(405)
def handle_405(_err):
    return jsonify(error="Method not allowed"), 405


# ---------- helpers ----------

def to_json(row):
    """Make a database row JSON-friendly: Decimal -> number, dates -> ISO 8601."""
    out = {}
    for key, value in row.items():
        if isinstance(value, Decimal):
            value = float(value)
        elif isinstance(value, date):  # also covers datetime
            value = value.isoformat()
        out[key] = value
    return out


def json_body():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise bad_request("Request body must be a JSON object")
    return body


def reject_unknown(body, allowed):
    unknown = set(body) - allowed
    if unknown:
        raise bad_request(f"Unknown or read-only fields: {', '.join(sorted(unknown))}")


def clean_text(field, value, required):
    if value is None:
        if required:
            raise bad_request(f"{field} is required")
        return None
    if not isinstance(value, str):
        raise bad_request(f"{field} must be a string")
    value = value.strip()
    if not value:
        if required:
            raise bad_request(f"{field} can't be blank")
        return None
    return value


def clean_number(field, value, low, high, nullable):
    if value is None:
        if nullable:
            return None
        raise bad_request(f"{field} is required")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise bad_request(f"{field} must be a number")
    value = Decimal(str(value))
    if not value.is_finite() or not (low <= value <= high):
        raise bad_request(f"{field} must be between {low} and {high}")
    return value


def clean_field(field, value):
    """Validate one item field and return the value to store."""
    if field in ("name", "location"):
        return clean_text(field, value, required=True)
    if field in ("dimensions", "assigned_job"):
        return clean_text(field, value, required=False)
    if field == "item_type":
        if value not in ITEM_TYPES:
            raise bad_request(f"item_type must be one of: {', '.join(ITEM_TYPES)}")
        return value
    if field == "status":
        if value not in STATUSES:
            raise bad_request(f"status must be one of: {', '.join(STATUSES)}")
        return value
    if field == "quantity":
        if isinstance(value, bool) or not isinstance(value, int):
            raise bad_request("quantity must be a whole number")
        if not (0 <= value <= MAX_QUANTITY):
            raise bad_request("quantity must be 0 or more")
        return value
    if field == "unit_value":
        return clean_number(field, value, Decimal(0), MAX_UNIT_VALUE, nullable=False)
    if field == "latitude":
        return clean_number(field, value, Decimal(-90), Decimal(90), nullable=True)
    if field == "longitude":
        return clean_number(field, value, Decimal(-180), Decimal(180), nullable=True)
    if field == "photo_url":
        value = clean_text(field, value, required=False)
        if value is not None and not value.startswith(("http://", "https://")):
            raise bad_request("photo_url must start with http:// or https://")
        return value
    if field == "demob_date":
        if value is None:
            return None
        try:
            return date.fromisoformat(value)
        except (TypeError, ValueError):
            raise bad_request("demob_date must be a date like 2026-12-31") from None
    raise bad_request(f"Unknown field: {field}")


def lock_item(conn, item_id):
    """Fetch an item and lock its row until the transaction ends, or raise 404."""
    item = conn.execute(
        f"SELECT {ITEM_COLUMNS} FROM items WHERE id = %s FOR UPDATE", (item_id,)
    ).fetchone()
    if item is None:
        raise not_found(item_id)
    return item


# ---------- routes ----------

@app.get("/")
def index():
    # Serve the demo page. Flask's default static folder is ./static.
    return app.send_static_file("index.html")


@app.get("/health")
def health():
    try:
        with db.connect() as conn:
            conn.execute("SELECT 1")
    except psycopg.Error:
        return jsonify(status="error", database="unreachable"), 503
    return jsonify(status="ok", database="ok")


@app.get("/items")
def list_items():
    filters = {"type": "item_type", "location": "location", "status": "status", "job": "assigned_job"}
    unknown = set(request.args) - set(filters)
    if unknown:
        raise bad_request(f"Unknown filters: {', '.join(sorted(unknown))}. Use: {', '.join(filters)}")
    if "type" in request.args and request.args["type"] not in ITEM_TYPES:
        raise bad_request(f"type must be one of: {', '.join(ITEM_TYPES)}")
    if "status" in request.args and request.args["status"] not in STATUSES:
        raise bad_request(f"status must be one of: {', '.join(STATUSES)}")

    conditions, params = [], []
    for param, column in filters.items():
        if param in request.args:
            # Case-insensitive match so "south yard" finds "South Yard".
            conditions.append(sql.SQL("lower({}) = lower(%s)").format(sql.Identifier(column)))
            params.append(request.args[param].strip())

    query = sql.SQL("SELECT " + ITEM_COLUMNS + " FROM items")
    if conditions:
        query += sql.SQL(" WHERE ") + sql.SQL(" AND ").join(conditions)
    query += sql.SQL(" ORDER BY id")

    with db.connect() as conn:
        rows = conn.execute(query, params).fetchall()
    return jsonify([to_json(r) for r in rows])


@app.get("/items/<int:item_id>")
def get_item(item_id):
    with db.connect() as conn:
        item = conn.execute(f"SELECT {ITEM_COLUMNS} FROM items WHERE id = %s", (item_id,)).fetchone()
    if item is None:
        raise not_found(item_id)
    return jsonify(to_json(item))


@app.post("/items")
def create_item():
    body = json_body()
    if "status" in body and body["status"] != "needs review":
        raise bad_request('New items start as "needs review". Verify the count with PATCH /items/<id>.')
    body.pop("status", None)
    reject_unknown(body, CREATE_FIELDS)
    missing = [f for f in REQUIRED_ON_CREATE if f not in body]
    if missing:
        raise bad_request(f"Missing required fields: {', '.join(missing)}")

    values = {field: clean_field(field, value) for field, value in body.items()}
    values["status"] = "needs review"

    query = sql.SQL("INSERT INTO items ({cols}) VALUES ({vals}) RETURNING " + ITEM_COLUMNS).format(
        cols=sql.SQL(", ").join(map(sql.Identifier, values)),
        vals=sql.SQL(", ").join(sql.Placeholder() * len(values)),
    )
    with db.connect() as conn:
        item = conn.execute(query, list(values.values())).fetchone()
    return jsonify(to_json(item)), 201


@app.patch("/items/<int:item_id>")
def update_item(item_id):
    body = json_body()
    if "location" in body:
        raise bad_request(f"location only changes through a move: POST /items/{item_id}/moves")
    reject_unknown(body, PATCH_FIELDS)
    if not body:
        raise bad_request("Nothing to update")

    values = {field: clean_field(field, value) for field, value in body.items()}

    with db.connect() as conn:
        current = lock_item(conn, item_id)
        if "quantity" in values and values["quantity"] != current["quantity"]:
            if values.get("status") == "verified":
                raise bad_request(
                    'Changing quantity sets status back to "needs review". '
                    "Verify the new count in a separate request."
                )
            values["status"] = "needs review"

        assignments = [
            sql.SQL("{} = %s").format(sql.Identifier(field)) for field in values
        ] + [sql.SQL("last_updated = now()")]
        query = sql.SQL("UPDATE items SET {sets} WHERE id = %s RETURNING " + ITEM_COLUMNS).format(
            sets=sql.SQL(", ").join(assignments)
        )
        item = conn.execute(query, [*values.values(), item_id]).fetchone()
    return jsonify(to_json(item))


@app.delete("/items/<int:item_id>")
def delete_item(item_id):
    with db.connect() as conn:
        item = lock_item(conn, item_id)
        has_moves = conn.execute(
            "SELECT EXISTS (SELECT 1 FROM item_moves WHERE item_id = %s) AS has_moves", (item_id,)
        ).fetchone()["has_moves"]
        if has_moves:
            raise ApiError(409, f"Item {item_id} has move history and can't be deleted")
        conn.execute("DELETE FROM items WHERE id = %s", (item_id,))
    return jsonify(deleted=to_json(item))


@app.post("/items/<int:item_id>/moves")
def move_item(item_id):
    body = json_body()
    reject_unknown(body, MOVE_FIELDS)
    to_location = clean_text("to_location", body.get("to_location"), required=True)
    moved_by = clean_text("moved_by", body.get("moved_by"), required=True)
    note = clean_text("note", body.get("note"), required=False)

    # One transaction: lock the item, log the move, update the location.
    # If any step fails, nothing is saved, so the item and its history can't disagree.
    with db.connect() as conn:
        item = lock_item(conn, item_id)
        if to_location.lower() == item["location"].lower():
            raise bad_request(f"Item {item_id} is already at {item['location']}")

        move = conn.execute(
            "INSERT INTO item_moves (item_id, quantity_moved, from_location, to_location, moved_by, note) "
            f"VALUES (%s, %s, %s, %s, %s, %s) RETURNING {MOVE_COLUMNS}",
            (item_id, item["quantity"], item["location"], to_location, moved_by, note),
        ).fetchone()
        item = conn.execute(
            f"UPDATE items SET location = %s, last_updated = now() WHERE id = %s RETURNING {ITEM_COLUMNS}",
            (to_location, item_id),
        ).fetchone()
    return jsonify(move=to_json(move), item=to_json(item)), 201


@app.get("/items/<int:item_id>/moves")
def list_moves(item_id):
    with db.connect() as conn:
        exists = conn.execute("SELECT 1 FROM items WHERE id = %s", (item_id,)).fetchone()
        if exists is None:
            raise not_found(item_id)
        moves = conn.execute(
            f"SELECT {MOVE_COLUMNS} FROM item_moves WHERE item_id = %s ORDER BY moved_at DESC, id DESC",
            (item_id,),
        ).fetchall()
    return jsonify([to_json(m) for m in moves])


if __name__ == "__main__":
    app.run()
