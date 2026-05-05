from flask import Flask, request, jsonify, render_template
from datetime import datetime
import requests
import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

app = Flask(__name__)

NOTION_TOKEN       = os.environ["NOTION_TOKEN"]
NOTION_DATABASE_ID = os.environ["NOTION_DATABASE_ID"]

MODE_EMOJI = {"Plan": "📋", "Execute": "⚡️", "Arrange": "🧹"}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/log", methods=["POST"])
def log_session():
    data = request.json
    mode         = data.get("mode")
    start_dt     = data.get("start")
    end_dt       = data.get("end")
    duration_sec = float(data.get("duration_sec", 0))
    note         = data.get("note", "")

    emoji = MODE_EMOJI.get(mode, "")
    label = f"{emoji} {mode}"

    headers = {
        "Authorization":  f"Bearer {NOTION_TOKEN}",
        "Content-Type":   "application/json",
        "Notion-Version": "2022-06-28",
    }
    body = {
        "parent": {"database_id": NOTION_DATABASE_ID},
        "properties": {
            "Session":        {"title":     [{"text": {"content": f"{label} | {end_dt}"}}]},
            "Mode":           {"select":    {"name": label}},
            "Date":           {"date":      {"start": start_dt, "end": end_dt}},
            "Duration (min)": {"number":    round(duration_sec / 60, 1)},
            "Duration (sec)": {"number":    round(duration_sec, 1)},
            "Note":           {"rich_text": [{"text": {"content": note}}]},
        },
    }

    try:
        r = requests.post("https://api.notion.com/v1/pages",
                          headers=headers, json=body, timeout=10)
        if r.status_code == 200:
            return jsonify({"ok": True})
        return jsonify({"ok": False, "error": r.text}), 500
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
