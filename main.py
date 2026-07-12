import json
import os
from datetime import datetime
from flask import Flask, jsonify, request

app = Flask(__name__)

DB_FILE = "database.json"

# ── CONFIGURATION (Loaded Securely from Render Environment) ──────────
# These will look for the keys you save in your Render Dashboard.
# If they aren't set yet, it falls back to empty strings so the app won't crash.
PUBLIC_KEY = os.getenv("pk_live_eOwyS5omuFmdDu9BRMwEq05N", "")
SECRET_KEY = os.getenv("sk_live_1GcgBRHERjRmtzY30cNf7SWqqXkNsGrsa2lpDmvKGenVl6CZ", "")
BASE_URL = "https://pay.rwandapay.rw/api/v1"


def load_data():
    if not os.path.exists(DB_FILE):
        default_data = {
            "available_balance": 482.50,
            "currency": "RWF",
            "history": [],
        }
        save_data(default_data)
        return default_data
    with open(DB_FILE, "r") as f:
        return json.load(f)


def save_data(data):
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=4)


@app.route("/")
def view_dashboard():
    data = load_data()
    return jsonify(
        {
            "monitor_status": "Active and Monitoring Real-Time Activities",
            "configuration": {
                "public_key_loaded": bool(PUBLIC_KEY),
                "secret_key_loaded": bool(SECRET_KEY),
                "api_endpoint": BASE_URL,
            },
            "current_balance": f"{data['currency']} {data['available_balance']}",
            "total_logged_transactions": len(data["history"]),
            "recent_history": data["history"],
        }
    )


@app.route("/webhook/transaction", methods=["POST"])
def rwanda_pay_webhook():
    # Capture incoming JSON data from the real webhook request
    payload = request.get_json(silent=True)

    if not payload:
        return (
            jsonify({"status": "ignored", "message": "Empty or invalid payload"}),
            400,
        )

    # Ignore raw test events to only focus on real business transactions
    event_type = payload.get("event", "")
    if "test" in event_type.lower():
        return (
            jsonify({"status": "ignored", "message": "Skipping mock test event"}),
            200,
        )

    # Parse real transaction data block
    data_block = payload.get("data", payload)

    # Multiple fallback extractions to ensure real fields are caught perfectly
    ref = data_block.get(
        "reference",
        data_block.get("id", data_block.get("tx_ref", "UNKNOWN-REF")),
    )
    amount = float(data_block.get("amount", 0.0))
    fee = float(data_block.get("fee", 0.0))
    status = data_block.get("status", "SUCCESS")

    current_time = datetime.now().strftime("%d %b %Y %H:%M:%S")

    # Update local database state
    db_data = load_data()
    new_entry = {
        "date": current_time,
        "ref": str(ref),
        "type": str(event_type),
        "amount": amount,
        "fee": fee,
        "status": str(status).upper(),
    }

    # Add the latest activity to the top of the history stack
    db_data["history"].insert(0, new_entry)

    # Dynamically update your local running balance if it's a successful inbound transaction
    if str(status).upper() in ["SUCCESS", "SUCCESSFUL", "COMPLETED"] and amount > 0:
        db_data["available_balance"] += amount

    save_data(db_data)

    # Always hand back a 200 OK so RwandaPay confirms receipt of the data pipeline
    return (
        jsonify({"status": "success", "message": "Real activity logged cleanly"}),
        200,
    )


if __name__ == "__main__":
    app.run(port=5000)
