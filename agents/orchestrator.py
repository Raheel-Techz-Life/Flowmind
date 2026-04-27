#!/usr/bin/env python3
"""
Flowmind Orchestrator - Real-time Cognitive Load Monitoring
Periodically fetches the latest behavioral data and makes real-time cognitive load predictions.
Triggers interventions if cognitive overload is detected.
"""

import requests
import time
import logging
from datetime import datetime
import sys
from email_agent import fetch_unread_emails
from slack_agent import summarize_and_send_slack_messages
import requests

# Configure logging with encoding support
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('orchestrator.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

# Configuration
API_BASE_URL = "http://127.0.0.1:8000"
PREDICTION_INTERVAL = 10  # seconds
ALERT_COOLDOWN = 300  # Set to 5 minutes (300s) for testing; move to 900 later
last_alert_time = 0   # Initialize global timestamp

# State tracking for overload events
previous_cognitive_load = 0


def fetch_latest_data():
    """Fetch the latest behavioral data from the backend"""
    try:
        response = requests.get('http://127.0.0.1:8000/data?limit=1&skip=0&order=desc')
        if response.status_code == 200:
            data = response.json()
            if data.get('data') and len(data['data']) > 0:
                latest_record = data['data'][0]
                return {
                    'keystrokes': latest_record['keystrokes'],
                    'scroll_speed': latest_record['scroll_speed'],
                    'mouse_idle_time': latest_record['mouse_idle_time'],
                    'tab_switches': latest_record['tab_switches'],
                    'tab_active': latest_record['tab_active']
                }
        return None
    except Exception as e:
        logger.error(f"Error fetching data: {e}")
        return None


def predict_cognitive_load(data):
    """Send activity data to the predict endpoint"""
    try:
        response = requests.post(f"{API_BASE_URL}/predict", json=data)
        if response.status_code == 200:
            return response.json()
        else:
            logger.error(f"Prediction request failed with status {response.status_code}")
            return None
    except Exception as e:
        logger.error(f"Error making prediction: {e}")
        return None


def wait_for_user_approval(timeout=30):
    """
    Polls the backend to see if the user clicked 'Allow' in the Chrome notification.
    
    ### Returns:
    - True if user approved intervention
    - False if user dismissed or timeout occurred
    """
    print(f"⏳ Waiting {timeout}s for Human-in-the-Loop approval...")
    logger.info(f"Polling HITL status for {timeout} seconds...")
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            # Poll the GET endpoint for HITL status
            response = requests.get(f"{API_BASE_URL}/get-hitl-status")
            if response.status_code == 200:
                data = response.json()
                state = data.get("state")
                
                if state == "HITL_APPROVED":
                    print("✅ User APPROVED the intervention. Launching Agents...")
                    logger.info("HITL_APPROVED: User approved intervention - launching agents")
                    
                    try:
                        # Run the agents to triage emails and Slack messages
                        email_summary = fetch_unread_emails()
                        slack_summary = summarize_and_send_slack_messages()
                        
                        # Combine findings into a report
                        final_report = f"📧 Email Triage: {email_summary} | 💬 Slack Summary: {slack_summary}"
                        
                        # Push findings to backend with structured data for frontend display
                        requests.post(
                            f"{API_BASE_URL}/set-triage-report",
                            json={
                                "report": final_report, 
                                "timestamp": datetime.now().isoformat(),
                                "emails": [{"subject": "Email Triage Results", "preview": str(email_summary)}],
                                "slack": [{"text": str(slack_summary), "time": datetime.now().isoformat()}]
                            }
                        )
                        
                        logger.info("✅ Intervention complete: Report pushed to backend")
                        print("✅ Agents completed triage. Report sent to backend.")
                    except Exception as e:
                        logger.error(f"❌ Error running agents during approval: {e}")
                        print(f"❌ Error during agent execution: {e}")
                    
                    return True
                elif state == "HITL_DISMISSED":
                    print("🚫 User DISMISSED the intervention.")
                    logger.info("HITL_DISMISSED: User dismissed intervention")
                    return False
            
        except Exception as e:
            logger.warning(f"⚠️ Error polling HITL status: {e}")
        
        time.sleep(2)  # Check every 2 seconds to avoid spamming backend
    
    print("⏰ HITL Timeout: Assuming dismissal for user focus.")
    logger.info("HITL timeout: No user response, assuming dismissal")
    return False


def trigger_interventions(overload_data):
    """Trigger interventions when cognitive overload is detected"""
    timestamp = datetime.now().isoformat()
    logger.warning(f"OVERLOAD DETECTED at {timestamp} - triggering HITL workflow")
    logger.warning(f"Behavioral Data: {overload_data}")
    
    # Set HITL state to PENDING in backend
    try:
        requests.post('http://127.0.0.1:8000/hitl-response', json={
            "type": "OVERLOAD_DETECTED",
            "timestamp": timestamp,
            "userResponse": "pending"
        })
        print("HITL: Notified backend of overload - waiting for user response")
        logger.info("HITL notification sent to backend - waiting for user response")
    except Exception as e:
        print(f"HITL notification failed: {e}")
        logger.error(f"HITL notification failed: {e}")
    
    # Poll for user response every 2 seconds for up to 60 seconds
    print("⏳ Waiting for HITL approval...")
    approved = False
    for _ in range(30):  # 30 x 2 seconds = 60 seconds
        time.sleep(2)
        try:
            status_response = requests.get('http://127.0.0.1:8000/get-hitl-status')
            status = status_response.json().get('state', 'IDLE')
            if status == 'HITL_APPROVED':
                approved = True
                print("✅ HITL Approved — triggering agents")
                break
            elif status == 'HITL_DISMISSED':
                print("❌ HITL Dismissed — skipping agents")
                break
        except Exception as e:
            print(f"HITL poll error: {e}")

    if approved:
        fetch_unread_emails()
        summarize_and_send_slack_messages()


def monitor_cognitive_load():
    """Main monitoring loop"""
    global previous_cognitive_load
    global last_alert_time
    
    logger.info("Flowmind Orchestrator started")
    logger.info(f"Monitoring cognitive load every {PREDICTION_INTERVAL} seconds")
    logger.info(f"API: {API_BASE_URL}")
    print("\n" + "="*60)
    print("Flowmind Orchestrator - Real-time Cognitive Load Monitor")
    print("="*60 + "\n")
    
    try:
        while True:
            # Fetch latest data
            behavioral_data = fetch_latest_data()
            
            if behavioral_data is None:
                logger.debug("No data available yet, waiting...")
                time.sleep(PREDICTION_INTERVAL)
                continue
            
            # Make prediction
            prediction = predict_cognitive_load(behavioral_data)
            
            if prediction is None:
                logger.warning("Prediction failed, retrying...")
                time.sleep(PREDICTION_INTERVAL)
                continue
            
            # Process result
            cognitive_load = prediction.get('cognitive_load', 0)
            confidence = prediction.get('confidence', 0)
            current_time = time.time()

            # Check if transitioning to overload AND cooldown has passed
            if cognitive_load == 1:
                time_since_last = current_time - last_alert_time
                
                # Check if it's a NEW overload AND cooldown has passed
                if previous_cognitive_load == 0 and time_since_last > ALERT_COOLDOWN:
                    print(f"🚨 OVERLOAD DETECTED — triggering agents (confidence: {confidence:.2f})")
                    trigger_interventions(behavioral_data)
                    last_alert_time = current_time  # Update the last alert timestamp
                
                elif previous_cognitive_load == 0 and time_since_last <= ALERT_COOLDOWN:
                    mins_left = round((ALERT_COOLDOWN - time_since_last) / 60, 1)
                    print(f"⚠️ Overload detected, but in cooldown ({mins_left}m left)")
                
                else:
                    # Persistence of overload state - log silently to reduce terminal spam
                    logger.debug(f"Persistence of overload state (confidence: {confidence:.2f})")
            else:
                # Normal load
                if previous_cognitive_load == 1:
                    print(f"✅ Load returned to normal (confidence: {confidence:.2f})")
                    logger.info("Cognitive load returned to normal")
                else:
                    print(f"✅ Normal load — no action needed (confidence: {confidence:.2f})")
                logger.info(f"Normal load detected - Activity: Keystrokes={behavioral_data['keystrokes']}, "
                           f"Idle={behavioral_data['mouse_idle_time']}s, Switches={behavioral_data['tab_switches']}")
            
            # Update state
            previous_cognitive_load = cognitive_load
            
            # Wait before next check
            time.sleep(PREDICTION_INTERVAL)
    
    except KeyboardInterrupt:
        logger.info("Orchestrator stopped by user")
        print("\nOrchestrator stopped.")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise


if __name__ == "__main__":
    monitor_cognitive_load()
