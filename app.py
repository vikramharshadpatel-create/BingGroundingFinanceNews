"""
Flask web application for the Financial News Analyst Agent.

Run with: python app.py
"""

from flask import Flask, render_template, request, jsonify
from agent import run_agent

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    body = request.get_json(force=True)
    ticker = body.get("ticker", "").strip().upper()
    time_range = body.get("time_range", "past 1 month").strip()

    if not ticker:
        return jsonify({"error": "Ticker symbol is required"}), 400

    try:
        result = run_agent(ticker, time_range)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5050)
