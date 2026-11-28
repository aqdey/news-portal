"""Flask server for the single-page Daily News Malaysia & Global Portal."""

from __future__ import annotations

import gzip
import threading

from flask import Flask, Response, jsonify, render_template, request

from feeds import get_news

app = Flask(__name__)


def _warm_cache_on_boot() -> None:
    try:
        get_news(force_refresh=False)
    except Exception:
        pass


threading.Thread(target=_warm_cache_on_boot, daemon=True).start()


@app.route("/")
def index() -> str:
    return render_template("index.html")


@app.route("/api/news")
def api_news():
    refresh = request.args.get("refresh", "0") == "1"
    data = get_news(force_refresh=refresh)
    if "gzip" in request.headers.get("Accept-Encoding", "").lower():
        payload = app.json.dumps(data).encode("utf-8")
        compressed = gzip.compress(payload, compresslevel=5)
        return Response(
            compressed,
            mimetype="application/json",
            headers={"Content-Encoding": "gzip", "Vary": "Accept-Encoding"},
        )
    return jsonify(data)


@app.route("/api/health")
def api_health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=4040, threaded=True)
