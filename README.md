# News Portal (Daily News)

A lightweight, self-hosted **Malaysia-first News & Viral Social Aggregator** running on Flask + Vanilla JS, optimized for desktop, tablet, and mobile in **GMT+8**.

## Features
- **5 Focused Tabs**: `Latest`, `Malaysia Local`, `Global`, `Cybersecurity`, `Technology`
- **Malaysia Local & Viral Strip**:
  - Compact **MY Viral & Social Media** mini-cards (Google Trends MY, Malaysian viral/tular feeds, SAYS, World of Buzz)
  - Local Malaysian feeds: **Lowyat.net**, **SoyaCincau (EN & BM)**, **SAYS**, **World of Buzz**, **Paul Tan**, **Amanz**, **TechNave**, **CARI Forum**, **Malay Mail**, **Free Malaysia Today**, **Astro Awani**, and **Google News MY (EN/BM)**
- **Freshness Rules**:
  - All sections filtered to the **last 7 days**
  - `Latest` aggregates stories from the **last 48 hours** across all categories
- **Real-Time Background Refresh**:
  - Shared connection-pooled `httpx.Client` refreshes feeds every **60 seconds**
  - All timestamps displayed in **GMT+8**
- **Clean Light UI**:
  - Instant keyword/source search, read-history dimming (`localStorage`), and responsive 3-col / 2-col / 1-col layout.

## Setup & Run

```bash
pip install -r requirements.txt
python3 app.py
```

Server listens on `0.0.0.0:4040` (e.g. `http://10.10.252.56:4040`).

## Project Structure
- `app.py` — Flask web server (`/`, `/api/news`, `/api/health`)
- `feeds.py` — Concurrent RSS/Atom aggregator, 7-day / 48-hour filtering, and 60s background refresher
- `templates/index.html` — Single-page HTML shell
- `static/style.css` — Responsive light-mode stylesheet
- `static/app.js` — Client state, search, tab switching, and 60s auto-refresh
