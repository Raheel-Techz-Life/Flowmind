# FlowMind 🧠

> Adaptive Workflow Automation via Multi-Agent Cognitive-Aware System

[![Python](https://img.shields.io/badge/Python-3.13-blue?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green?logo=fastapi)](https://fastapi.tiangolo.com)
[![Chrome Extension](https://img.shields.io/badge/Chrome-Manifest%20V3-yellow?logo=googlechrome)](https://developer.chrome.com/docs/extensions/mv3/)
[![IEEE](https://img.shields.io/badge/IEEE%20CS-Bangalore%20Chapter%202026-lightblue)](https://ieee.org)

FlowMind monitors your real-time behavioral signals (keystrokes, scroll speed, mouse idle, tab switches) to predict **cognitive overload**. When overload is detected, a multi-agent system automatically triages your digital noise — summarizing unread emails and Slack messages — so you can stay in flow.

---

## How It Works

```
Chrome Extension
  │  Captures keystrokes/scroll/mouse idle/tab switches every 5s
  │
  ▼
FastAPI Backend  (port 8001)
  │  Logs activity → SQLite DB
  │  ML Model predicts load: 0=Normal · 1=Overload
  │
  ▼
Orchestrator (polls every 10s)
  │  Overload detected?
  ├─ Yes → HITL checkpoint popup (approve / dismiss)
  │         └─ Approved → Email Agent + Slack Agent summarize & surface
  └─ No  → Continue monitoring
```

**ML Model:** Random Forest Classifier trained on 4 behavioral features.  
**HITL (Human-in-the-Loop):** A confirmation popup fires before agents act — you stay in control.  
**Do-Not-Disturb:** Suppress notifications anytime via the extension popup.

---

## Project Structure

```
flowmind/
├── agents/
│   ├── orchestrator.py     # Polls backend, triggers interventions
│   ├── email_agent.py      # Fetches & summarizes unread Gmail (OAuth2)
│   ├── slack_agent.py      # Summarizes recent Slack channel history
│   └── requirements.txt
├── backend/
│   ├── main.py             # FastAPI app — activity logging, prediction, HITL
│   ├── database.py         # SQLAlchemy models (ActivityLog, HITLLog, etc.)
│   ├── schemas.py          # Pydantic request/response schemas
│   ├── config.py           # App configuration
│   ├── requirements.txt
│   └── start_server.sh / start_server.ps1
├── extension/
│   ├── manifest.json       # Manifest V3
│   ├── background.js       # Service worker — aggregates & sends metrics
│   ├── content.js          # Tracks keystrokes, scroll, mouse idle per tab
│   ├── hitl.js             # Renders HITL checkpoint popup
│   └── popup.html/js       # Extension popup — DND toggle + status
├── frontend/
│   └── dashboard.html      # Live activity dashboard
├── ml_model/
│   ├── train_model.py      # Training script (Random Forest)
│   ├── predict.py          # Inference helper used by backend
│   └── model.pkl           # Trained binary classifier
├── start_flowmind.ps1      # One-click launcher (Windows)
└── README.md
```

---

## Quick Start

### Prerequisites
- Python 3.13
- Google Chrome
- Gmail + Slack OAuth credentials (see below)

### 1. Clone & set up environment

```bash
git clone https://github.com/Raheel-Techz-Life/Flowmind.git
cd flowmind
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / Mac
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r backend/requirements.txt
pip install -r agents/requirements.txt
```

### 3. Configure credentials

Copy the example env and fill in your values:

```bash
cp backend/.env.example backend/.env
```

For Gmail and Slack OAuth, place your `credentials.json` and `token.json` inside the `agents/` folder (see [`agents/README.md`](agents/README.md)).

### 4. Start the backend

```bash
cd backend
python -m uvicorn main:app --port 8001
```

### 5. Start the orchestrator (separate terminal)

```bash
cd agents
python orchestrator.py
```

### 6. Load the Chrome extension

1. Open Chrome → `chrome://extensions/`
2. Enable **Developer mode**
3. Click **Load unpacked** → select the `extension/` folder
4. The extension icon appears in your toolbar — click it to view status or toggle DND

---

## Configuration

| Setting | File | Default | Notes |
|---|---|---|---|
| Backend port | `backend/.env` | `8001` | Don't change — extension hardcodes this |
| Prediction interval | `agents/orchestrator.py` | `10s` | How often overload is checked |
| Alert cooldown | `agents/orchestrator.py` | `300s` | Min time between interventions |
| Data collection interval | `extension/background.js` | `5s` | How often metrics are sent |

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/activity` | Log a batch of behavioral metrics |
| `GET` | `/predict` | Get current cognitive load prediction |
| `GET` | `/hitl/status` | Check HITL checkpoint state |
| `POST` | `/hitl/respond` | Approve or dismiss an intervention |
| `GET` | `/dnd` | Get Do-Not-Disturb status |
| `POST` | `/dnd` | Toggle DND |
| `GET` | `/export/csv` | Export all activity logs as CSV |
| `GET` | `/health` | Health check |

---

## Development Rules

- **Never commit** `credentials.json`, `token.json`, `.env`, or `*.db` — all gitignored
- **Python 3.13** — pinned: `sqlalchemy==2.0.36`, `fastapi==0.115.0`
- **Port 8001** — hardcoded in the extension, don't change it

---

## Team

**Raheel Hosmani** — Lead  
Mrunali Patil · Chandrika Jadhav · Faizan Kankudti

*KLE Institute of Technology, Hubballi*  
*IEEE CS Bangalore Chapter Internship 2026*

---

## Roadmap

- [x] Real-time behavioral signal capture (Chrome Extension)
- [x] FastAPI backend with SQLite persistence
- [x] Random Forest cognitive load classifier
- [x] Multi-agent orchestration (Email + Slack)
- [x] HITL checkpoint before agent interventions
- [x] Do-Not-Disturb mode
- [ ] Diverse multi-user data collection for model retraining
- [ ] NASA-TLX formal user study for IEEE paper
- [ ] Dashboard UI improvements
- [ ] Mobile companion app
