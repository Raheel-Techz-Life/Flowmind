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

## Email Agent

### `email_agent.py`

Integrates with Gmail API to fetch and filter important emails, preventing notification overload during high cognitive load periods.

**Features:**
- OAuth 2.0 authentication with Gmail
- Filters unread emails by importance (starred) or known senders
- Fetches up to 10 most recent unread emails
- Pretty-prints subject and sender information
- Secure credential storage with token.pickle
- Comprehensive error handling and logging

**Setup:**

1. **Get Gmail API credentials:**
   ```bash
   python email_agent.py setup
   ```
   Follow the instructions to:
   - Go to https://console.cloud.google.com/apis/credentials
   - Create OAuth 2.0 credentials for "Desktop application"
   - Download credentials as `credentials.json` in the agents folder

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

**Usage:**

```bash
python email_agent.py
```

**Output Example:**
```
======================================================================
Flowmind Email Agent - Important Emails
======================================================================

Found 3 important email(s):

1. Subject: Q3 Project Review - Action Required
   From: Jane Doe <jane@company.com>
   Email: jane@company.com
   Status: STARRED, KNOWN SENDER

2. Subject: Team Meeting - 2:00 PM Today
   From: Team Lead <team@company.com>
   Email: team@company.com
   Status: KNOWN SENDER

3. Subject: Budget Approved!
   From: Finance <finance@company.com>
   Email: finance@company.com
   Status: STARRED
```

**Configuration:**

Add important senders to the `KNOWN_SENDERS` set in `email_agent.py`:

```python
KNOWN_SENDERS = {
    'boss@company.com',
    'team@company.com',
    'important.contact@client.com',
}
```

**Files:**
- `credentials.json` - OAuth 2.0 credentials (create via Google Cloud Console)
- `token.pickle` - Cached authentication token (auto-created after first run)
- `email_agent.log` - Detailed logs of all email fetches

**Integration with Orchestrator:**

The email agent can be called by the orchestrator when cognitive overload is detected to:
- Surface only critical emails that need immediate attention
- Prevent inbox overload notifications
- Help users focus on essential communications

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
6. **SlackAgent** - Send messages to Slack channels during overload
7. **CalendarAgent** - Check availability and suggest meeting times

## Implemented Agents

✅ **Orchestrator** - Real-time cognitive load monitoring and coordination
✅ **Email Agent** - Gmail integration for important email filtering

## Dependencies

- `requests` - HTTP client for API calls
- `google-auth` - Google authentication library
- `google-auth-oauthlib` - OAuth 2.0 authentication flow
- `google-api-python-client` - Gmail API client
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
