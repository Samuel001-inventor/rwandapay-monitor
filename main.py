import json
import os
from datetime import datetime
from flask import Flask, jsonify, request

app = Flask(__name__)

DB_FILE = "database.json"


# --- HELPER FUNCTIONS TO MANAGE PERMANENT STORAGE ---
def load_data():
    """Loads the business balance and logs from the JSON file."""
    if not os.path.exists(DB_FILE):
        # Default starting data matching your dashboard screenshot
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
                },
                {
                    "date": "11 Jul 2026 16:03:48",
                    "ref": "ea6f82bf-a6ba-4def",
                    "type": "Collection",
                    "amount": 100.0,
                    "fee": 3.5,
                    "status": "SUCCESS",
                },
            ],
        }
        save_data(default_data)
        return default_data

    with open(DB_FILE, "r") as f:
        return json.load(f)


def save_data(data):
    """Saves the current data state back to the JSON file."""
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=4)


def add_log_entry(action_type, ref, tx_type, amount, fee, status):
    """Formats and appends a transaction/action directly into history."""
    data = load_data()
    current_time = datetime.now().strftime("%d %b %Y %H:%M:%S")

    new_entry = {
        "date": current_time,
        "ref": ref,
        "type": f"{action_type} ({tx_type})",
        "amount": amount,
        "fee": fee,
        "status": status,
    }

    data["history"].insert(0, new_entry)  # Add newest actions to the top

    # If it's a successful payment collection, update the live balance
    if status == "SUCCESS" and action_type == "Collection":
        data["available_balance"] += amount
    # If it's a successful withdrawal, deduct the money
    elif status == "SUCCESS" and action_type == "Withdrawal":
        data["available_balance"] -= amount

    save_data(data)
    print(f"Logged Action: {action_type} | Status: {status} | Ref: {ref}")


# --- API ROUTES FOR MONITORING ---


@app.route("/")
def view_dashboard():
    """Returns the current status of your business monitor."""
    data = load_data()
    return jsonify(
        {
            "monitor_status": "Active",
            "current_balance": f"{data['currency']} {data['available_balance']}",
            "total_logged_actions": len(data["history"]),
            "recent_history": data["history"][:5],  # Shows top 5 latest trials
        }
    )


@app.route("/webhook/transaction", methods=["POST"])
def rwanda_pay_webhook():
    """Listens directly to incoming trials and actions from RwandaPay."""
    payload = request.get_json()

    if not payload:
        return jsonify({"error": "No data received"}), 400

    # Extract info sent by RwandaPay's servers
    ref = payload.get("reference", "N/A")
    tx_type = payload.get("type", "Collection")
    amount = float(payload.get("amount", 0.0))
    fee = float(payload.get("fee", 0.0))
    status = payload.get(
        "status", "FAILED"
    )  # Should match SUCCESS, FAILED, PENDING

    # Log the action instantly
    add_log_entry("Collection", ref, tx_type, amount, fee, status)

    return jsonify({"status": "received_and_monitored"}), 200


if __name__ == "__main__":
    # Start app locally if run directly
    app.run(port=5000)
