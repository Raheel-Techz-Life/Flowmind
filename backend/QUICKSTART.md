# Flowmind Backend - Quick Start Guide

## 📋 Requirements

- Python 3.8 or higher
- pip (Python package manager)
- Chrome extension (from `extension/` folder)

## 🚀 Quick Start (Windows)

### 1. Install Dependencies

```powershell
cd backend
pip install -r requirements.txt
```

### 2. Start the Server

```powershell
# Option 1: Using the startup script
.\start_server.ps1

# Option 2: Using Python directly
python main.py

# Option 3: Using uvicorn directly
uvicorn main:app --reload
```

The server will start at `http://localhost:8000`

### 3. Verify Server is Running

Open your browser and go to:
- **Swagger API Docs:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **Health Check:** http://localhost:8000/health

## 🚀 Quick Start (macOS/Linux)

### 1. Install Dependencies

```bash
cd backend
pip3 install -r requirements.txt
```

### 2. Start the Server

```bash
# Option 1: Using the startup script
chmod +x start_server.sh
./start_server.sh

# Option 2: Using Python directly
python3 main.py

# Option 3: Using uvicorn directly
uvicorn main:app --reload
```

## 🔌 Connect Chrome Extension

### 1. Update Extension's background.js

Replace the `background.js` in your Chrome extension with the updated version provided at `backend/background_updated.js`:

```bash
# Option A: Copy the updated file
Copy backend\background_updated.js to extension\background.js

# Option B: Manually update the file
# Add to background.js in the chrome.runtime.onMessage listener:

const API_URL = 'http://localhost:8000/track';

async function sendToBackend(data) {
  const payload = {
    keystrokes: data.keystrokesPerSecond || 0,
    scroll_speed: parseFloat(data.scrollSpeed) || 0.0,
    mouse_idle_time: data.mouseIdleTime || 0,
    tab_switches: data.tabSwitches || 0,
    tab_active: data.isTabActive || true,
    timestamp: data.timestamp
  };

  try {
    const response = await fetch(API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (response.ok) {
      console.log('✅ Data sent to backend');
    }
  } catch (error) {
    console.warn('⚠️ Backend unavailable:', error.message);
  }
}
```

### 2. Reload Chrome Extension

1. Go to `chrome://extensions/`
2. Find "Activity Tracker"
3. Click the **reload** icon
4. The extension will now send data to your backend

## 🧪 Test the API

### Using Python Test Script

```bash
cd backend
python test_api.py
```

This will:
- ✅ Check health status
- ✅ Send test activity data
- ✅ Retrieve stored data
- ✅ Get summary statistics
- ✅ Test bulk inserts

### Using curl (Command Line)

```bash
# Test health
curl http://localhost:8000/health

# Send activity data
curl -X POST http://localhost:8000/track \
  -H "Content-Type: application/json" \
  -d '{
    "keystrokes": 45,
    "scroll_speed": 150.25,
    "mouse_idle_time": 2,
    "tab_switches": 3,
    "tab_active": true,
    "timestamp": "2024-03-26T14:30:00Z"
  }'

# Get all data
curl http://localhost:8000/data?limit=10

# Get summary
curl http://localhost:8000/data/summary
```

## 📊 View Data in Browser

Once data is being sent from the extension:

1. Go to http://localhost:8000/docs
2. Click on one of the endpoints
3. Click "Try it out"
4. View responses in real-time

## 🗄️ Database

The database is automatically created in the backend folder:

```
backend/
├── flowmind.db          # SQLite database (auto-created)
├── main.py
├── database.py
└── ...
```

To inspect the database:

```bash
# Windows
sqlite3 flowmind.db

# macOS/Linux
sqlite3 flowmind.db

# Then in sqlite3:
sqlite> SELECT * FROM activity_logs LIMIT 5;
sqlite> .quit
```

## 🔧 Configuration

### Change Backend Port

Edit `main.py` and change:

```python
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001, reload=True)  # Change 8000 to 8001
```

### Change Extension API URL

Edit `background.js` in the extension:

```javascript
const API_URL = 'http://localhost:8001/track';  // Update this URL
```

Then reload the extension in Chrome.

## 📝 API Endpoints Reference

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/health` | Check if server is running |
| POST | `/track` | Send activity data from extension |
| GET | `/data` | Retrieve all activity logs |
| GET | `/data/summary` | Get statistics summary |
| DELETE | `/data` | Clear all data |

## 🐛 Troubleshooting

### "Connection refused" error

- Ensure FastAPI server is running
- Check if port 8000 is not in use
- Try a different port (8001, 8002, etc.)

### "CORS error" in Chrome extension

- CORS is already configured in `main.py`
- Add extension ID to CORS origins if needed:

```python
allow_origins=["chrome-extension://<YOUR_EXTENSION_ID>"]
```

### "Database locked" error

- Close other connections to the database
- Restart the FastAPI server

### "No module named" error

- Run: `pip install -r requirements.txt`
- Check Python version: `python --version` (should be 3.8+)

## 📚 Additional Resources

- FastAPI Documentation: https://fastapi.tiangolo.com/
- SQLAlchemy Documentation: https://docs.sqlalchemy.org/
- Chrome Extension Documentation: https://developer.chrome.com/docs/extensions/

## 💡 Tips

1. **Keep terminal open** - Don't close the FastAPI server terminal while testing
2. **Hot reload** - The server auto-reloads when you modify files (use `--reload` flag)
3. **Check logs** - Watch the server logs to see activity as it comes in
4. **Use Swagger UI** - Go to `/docs` for interactive API testing
5. **Test data** - Use `test_api.py` to populate the database quickly

## ✅ Verification Checklist

- [ ] Python 3.8+ installed
- [ ] Dependencies installed: `pip install -r requirements.txt`
- [ ] Server running: `python main.py`
- [ ] Health check passing: `http://localhost:8000/health`
- [ ] Swagger UI accessible: `http://localhost:8000/docs`
- [ ] Chrome extension installed
- [ ] Extension's `background.js` updated with API URL
- [ ] Extension reloaded in Chrome
- [ ] Test data sent successfully
- [ ] Data visible in `/data` endpoint

## 🎉 You're Ready!

Once all checks pass, your Flowmind system is ready to track activity!

1. Browse normally with the Chrome extension
2. Open Dev Tools (F12) to see logs
3. Check `http://localhost:8000/docs` to see data in real-time
4. Use API to query and analyze your activity data

Happy tracking! 🚀
