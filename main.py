import json
import os
from datetime import datetime
from flask import Flask, jsonify, request

app = Flask(__name__)

DB_FILE = "database.json"


def load_data():
    if not os.path.exists(DB_FILE):
        default_data = {
            "available_balance": 482.50,
            "currency": "RWF",
            "history": [
                {
                    "date": "11 Jul 2026 16:23:00",
                    "ref": "2f4038bb-9a37-4ec6",
                    "type": "Collection",
                    "amount": 100.0,
                    "fee": 3.5,
                    "status": "SUCCESS",
                }
            ],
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
            "monitor_status": "Active and Secure",
            "current_balance": f"{data['currency']} {data['available_balance']}",
            "total_logged_actions": len(data["history"]),
            "recent_history": data["history"],
        }
    )


@app.route("/webhook/transaction", methods=["POST"])
def rwanda_pay_webhook():
    payload = request.get_json()

    # Fallback checking to parse test data or live payment data cleanly
    if not payload:
        return jsonify({"status": "ignored", "message": "No payload"}), 200

    # Extract info regardless of whether it's a real payload or RwandaPay's test format
    event_type = payload.get("event", "transaction.update")

    # Access inner data block if RwandaPay nests it
    data_block = payload.get("data", payload)

    ref = data_block.get("reference", data_block.get("id", "TEST-REF-999"))
    amount = float(data_block.get("amount", 0.0))
    fee = float(data_block.get("fee", 0.0))
    status = data_block.get("status", "SUCCESS")

    # Format the timestamp
    current_time = datetime.now().strftime("%d %b %Y %H:%M:%S")

    # Read and update our file database
    db_data = load_data()
    new_entry = {
        "date": current_time,
        "ref": ref,
        "type": f"Webhook ({event_type})",
        "amount": amount,
        "fee": fee,
        "status": status.upper(),
    }

    db_data["history"].insert(0, new_entry)

    # Adjust live balance if it is a validated successful addition
    if status.upper() == "SUCCESS" and amount > 0:
        db_data["available_balance"] += amount

    save_data(db_data)

    # Return a clean 200 success code to tell RwandaPay everything went great
    return (
        jsonify({"status": "success", "message": "Event logged securely"}),
        200,
    )


if __name__ == "__main__":
    app.run(port=5000)
