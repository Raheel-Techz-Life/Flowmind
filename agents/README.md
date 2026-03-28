# Flowmind Agents

Autonomous agents that monitor, analyze, and respond to cognitive load states detected by the Flowmind system.

## Overview

The agents folder contains intelligent components that:
- Monitor real-time cognitive load predictions
- Trigger interventions when overload is detected
- Manage user notifications and focus modes
- Collect analytics and generate insights

## Orchestrator

### `orchestrator.py`

The main coordination agent that continuously monitors cognitive load and triggers interventions.

**Features:**
- Polls `/data` endpoint for latest behavioral data every 10 seconds
- Sends data to `/predict` endpoint for cognitive load classification
- Logs all predictions to `orchestrator.log`
- Triggers intervention workflows on overload detection
- Graceful error handling and retry logic

**Usage:**
```bash
python orchestrator.py
```

**Output:**
```
============================================================
Flowmind Orchestrator - Real-time Cognitive Load Monitor
============================================================

✅ Normal load — no action needed (confidence: 0.97)
✅ Normal load — no action needed (confidence: 0.97)
🚨 OVERLOAD DETECTED — triggering agents (confidence: 0.65)
```

**Configuration:**
- `API_BASE_URL = "http://127.0.0.1:8000"` - Backend API endpoint
- `PREDICTION_INTERVAL = 10` - Seconds between predictions

**Log File:**
- `orchestrator.log` - Contains detailed predictions and overload events

## Architecture

```
Orchestrator
    ↓
GET /data (latest behavioral data)
    ↓
POST /predict (cognitive load prediction)
    ↓
Result: cognitive_load ∈ {0, 1}
    ├─ 0: Normal load → Log & continue
    └─ 1: Overload detected → trigger_interventions()
```

## Future Agents

Planned agents for extended functionality:

1. **NotificationAgent** - Send user notifications and alerts
2. **FocusModeAgent** - Activate focus/do-not-disturb modes
3. **BreakAgent** - Recommend breaks and suggest activities
4. **AnalyticsAgent** - Generate insights and trends
5. **AdaptiveAgent** - Learn from user behavior and adapt predictions

## Dependencies

- `requests` - HTTP client for API calls
- `logging` - Built-in Python logging
- `time` - Timing and scheduling

## Error Handling

The orchestrator gracefully handles:
- Backend API unavailability
- No data in the database yet
- Prediction failures with automatic retry
- User interruption (Ctrl+C)

## Logging

All predictions and overload events are logged to `orchestrator.log`:
```
2026-03-28 20:09:47,761 - INFO - Flowmind Orchestrator started
2026-03-28 20:09:47,762 - INFO - Monitoring cognitive load every 10 seconds
2026-03-28 20:10:15,043 - INFO - Normal load detected - Activity: Keystrokes=25, Idle=2s, Switches=1
2026-03-28 20:10:25,156 - WARNING - Overload detected at 2026-03-28T20:10:25.156789 - Behavioral Data: {...}
```

## Next Steps

1. Implement actual intervention triggers
2. Add notification system integration
3. Build analytics dashboard
4. Create adaptive learning system
5. Deploy to production environment
