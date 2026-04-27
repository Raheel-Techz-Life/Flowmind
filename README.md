**FlowMind 🧠**

Adaptive Workflow Automation via Multi-Agent Cognitive-Aware System
IEEE CS Bangalore Chapter Internship 2026

FlowMind is an autonomous orchestration system that monitors real-time behavioral signals to predict cognitive overload. When overload is detected, a multi-agent system automatically triages digital noise to protect your focus.


Raheel Hosmani (Lead)

Mrunali Patil | Chandrika Jadhav | Faizan Kankudti

College: KLE Institute of Technology, Hubballi

**🚀 Getting Started (Quick Start)
1. Environment Preparation**
Bash
# Clone the repo
git clone https://github.com/Raheel-Techz-Life/Flowmind.git
cd flowmind

# Activate the Virtual Environment (Mandatory)
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate
**2. Launching the System**
You must run the following in two separate terminals with .venv active:

Terminal 1: FastAPI Backend
Bash
cd backend
python -m uvicorn main:app --port 8001
Terminal 2: AI Orchestrator
Bash
cd agents
python orchestrator.py
**3. Loading the Extension**
Open Chrome and go to chrome://extensions/.

Toggle Developer Mode to ON.

Click Load unpacked and select the extension folder from this project.

🏗️ Architecture & Ports
Sensor: Chrome Extension capturing keystrokes, scroll, and tab switches every 5s.

Backend: FastAPI running on Port 8001 (Internal DB: flowmind.db).

Intelligence: Random Forest Classifier (ml_model/model.pkl) predicts load (0=Normal, 1=Overload).

Agents:

orchestrator.py: The brain that polls data every 10s and triggers interventions.

email_agent.py: Fetches unread Gmail via OAuth2.

slack_agent.py: Summarizes recent channel history.

🛡️ Strict Development Rules
NO COMMITS: Never push credentials.json, token.json, .env, or .db files.

PYTHON 3.13: Use pinned versions: sqlalchemy==2.0.36, fastapi==0.115.0.

PORT: Always use 8001 for the backend to avoid system conflicts.

📂 Project Structure
Plaintext
flowmind/
├── agents/             # Orchestrator, Email, and Slack Agents
├── backend/            # FastAPI source and SQLite database
├── extension/          # Manifest V3 Chrome Extension
├── ml_model/           # Trained model and training scripts
└── README.md           # You are here
⏳ Pending High Priorities
HITL Checkpoint UI: Adding a "Yes/No" popup before agents fire.

Diverse Data Retrain: Collecting 10-15 user samples to fix overfitting.

NASA-TLX Study: Formal controlled user testing for the IEEE paper.



_**start backend using **_

    cd C:\Users\ADMIN\OneDrive\Desktop\flowmind
    .venv\Scripts\activate
    cd backend
    python -m uvicorn main:app --port 8001
_**
start orchestrar using**_

    cd C:\Users\ADMIN\OneDrive\Desktop\flowmind
    .venv\Scripts\activate
    cd agents
    python orchestrator.py
