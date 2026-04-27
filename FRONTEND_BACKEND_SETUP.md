# Flowmind Frontend & Backend Integration Guide

This document explains how to run the Flowmind frontend and backend together.

## Architecture

The Flowmind system consists of:

- **Backend**: FastAPI server running on `http://localhost:8000`
  - REST API for activity tracking, predictions, and HITL management
  - Serves the frontend dashboard via static file serving
  - SQLite database for storing activity logs

- **Frontend**: HTML5 dashboard served from the backend
  - Real-time cognitive load monitoring visualization
  - Shows behavioral signals (keystrokes, scroll speed, mouse idle time, tab switches)
  - HITL (Human-In-The-Loop) approval interface
  - Email and Slack triage results

- **Browser Extension**: Chrome extension that captures user activity
  - Installed in the `extension/` folder
  - Sends activity data to the backend `/track` endpoint

## Quick Start

### 1. Install Backend Dependencies

```powershell
cd backend
pip install -r requirements.txt
```

### 2. Start the Backend Server

```powershell
# Option 1: Using the startup script
.\start_server.ps1

# Option 2: Using Python directly
python main.py

# Option 3: Using uvicorn directly
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The backend will start at `http://localhost:8000`

### 3. Access the Frontend

Once the backend is running, you can access the Flowmind Dashboard at:

- **Dashboard**: http://localhost:8000/dashboard/dashboard.html
- **API Documentation**: http://localhost:8000/docs
- **API Root**: http://localhost:8000

## Frontend Integration Details

### Frontend Features

The dashboard displays:

1. **Cognitive Load Status**: Main hero section showing NORMAL or OVERLOADED status
2. **Confidence Gauge**: Visual representation of prediction confidence (0-100%)
3. **Signal Cards**: Real-time display of:
   - Keystrokes per 5 seconds
   - Scroll speed (pixels/second)
   - Mouse idle time (seconds)
   - Tab switches count
4. **Email Triage Panel**: Shows triaged emails when overload is detected
5. **Slack Summary Panel**: Shows summarized Slack messages
6. **HITL Panel**: Allows user to approve or dismiss HITL actions
7. **Activity Log**: Real-time log of dashboard events

### API Endpoints Used by Frontend

The frontend communicates with the backend via REST API:

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/data?limit=1&skip=0&order=desc` | Fetch latest activity data |
| POST | `/predict` | Get cognitive load prediction |
| GET | `/get-hitl-status` | Check HITL approval status |
| POST | `/hitl-response` | Send HITL approval/dismissal |
| GET | `/get-triage-report` | Fetch email/Slack triage results |

### Frontend Configuration

The frontend API endpoint is configured in `frontend/dashboard.html`:

```javascript
const API = 'http://127.0.0.1:8000';
```

This is automatically set to the correct backend URL. If you run the backend on a different port or host, update this line in the HTML file.

## Backend Integration Details

### Static File Serving

The backend automatically serves the frontend dashboard as static files. When running:

1. The backend mounts the `frontend/` directory at `/dashboard`
2. Accessing `http://localhost:8000/dashboard/dashboard.html` serves the HTML file
3. All CSS and JavaScript are embedded in the HTML file

### CORS Configuration

The backend has CORS (Cross-Origin Resource Sharing) enabled to allow:
- Chrome extension to send data from any origin
- Frontend to make API requests
- Third-party tools to interact with the API

### Database

The backend uses SQLite database (`flowmind.db`) stored in the `backend/` directory:

- **ActivityLog**: Stores behavioral data from the extension
- **HITLLog**: Stores HITL approval/dismissal decisions

## Extension Integration

### Setting Up the Chrome Extension

1. Copy `backend/background_updated.js` to `extension/background.js`
2. Or manually update the API URL in `extension/background.js`:

```javascript
const API_URL = 'http://localhost:8000/track';
```

3. Load the extension in Chrome:
   - Open `chrome://extensions/`
   - Enable "Developer mode" (top right)
   - Click "Load unpacked"
   - Select the `extension/` folder

The extension will start sending activity data to the backend immediately.

## Troubleshooting

### Dashboard shows "OFFLINE"

1. **Check backend is running**: Visit `http://localhost:8000/health`
2. **Check port 8000 is available**: 
   ```powershell
   netstat -ano | findstr :8000
   ```
3. **Check firewall**: Ensure port 8000 isn't blocked

### Dashboard shows data but predictions aren't working

1. **Check ML model exists**: Verify `ml_model/model.pkl` is present
2. **Check backend logs**: Look for errors about model loading

### Frontend not updating

1. **Check browser console**: Press F12, check Console tab for errors
2. **Check polling interval**: Frontend polls every 5 seconds
3. **Clear browser cache**: Press Ctrl+Shift+Delete

### Chrome extension not sending data

1. **Check extension is enabled**: Go to `chrome://extensions/`
2. **Check API URL**: Verify the URL in extension background script
3. **Check browser console**: Open extension options to see logs

## Performance Tips

### For Development

- Use `--reload` flag with uvicorn for auto-reload on code changes
- Check browser DevTools (F12) for frontend performance

### For Production

- Remove the `--reload` flag from uvicorn
- Set appropriate database indexes
- Consider using a production ASGI server like Gunicorn

## File Locations

```
flowmind/
├── backend/
│   ├── main.py                 # FastAPI application
│   ├── database.py             # SQLAlchemy models
│   ├── schemas.py              # Pydantic schemas
│   ├── config.py               # Configuration
│   ├── requirements.txt         # Python dependencies
│   ├── flowmind.db            # SQLite database
│   ├── model.pkl              # ML model (in ml_model/)
│   ├── start_server.ps1        # Windows startup script
│   └── start_server.sh         # Linux/Mac startup script
│
├── frontend/
│   └── dashboard.html          # Dashboard (served from backend)
│
├── extension/
│   ├── manifest.json
│   ├── background.js           # Extension background script
│   ├── content.js
│   └── popup.html
│
└── ml_model/
    ├── model.pkl              # Trained ML model
    └── train_model.py         # Model training script
```

## Next Steps

1. **Customize Dashboard**: Edit `frontend/dashboard.html` to change styles or layout
2. **Train ML Model**: Use `ml_model/train_model.py` with your own data
3. **Integrate Agents**: Connect the backend to the orchestrator for email/Slack triage
4. **Deploy**: Use Docker or cloud deployment for production

## API Documentation

Visit `http://localhost:8000/docs` for interactive Swagger UI documentation of all API endpoints.

---

For questions or issues, check the individual README files in each directory:
- Backend: `backend/README.md`
- Frontend: Not yet documented (see FRONTEND_BACKEND_SETUP.md)
- Extension: `extension/README.md`
- ML Model: `ml_model/README.md`
