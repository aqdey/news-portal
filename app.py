"""Flask server for the single-page Daily News Malaysia & Global Portal."""

from __future__ import annotations

from flask import Flask, jsonify, render_template, request

from feeds import get_news

app = Flask(__name__)


@app.route("/")
def index() -> str:
    return render_template("index.html")


@app.route("/api/news")
def api_news():
    refresh = request.args.get("refresh", "0") == "1"
    data = get_news(force_refresh=refresh)
    return jsonify(data)


@app.route("/api/health")
def api_health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=4040, threaded=True)
