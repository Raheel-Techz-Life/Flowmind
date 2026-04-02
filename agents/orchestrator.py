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
API_BASE_URL = "http://127.0.0.1:8001"
PREDICTION_INTERVAL = 10  # seconds
ALERT_COOLDOWN = 300  # Set to 5 minutes (300s) for testing; move to 900 later
last_alert_time = 0   # Initialize global timestamp

# State tracking for overload events
previous_cognitive_load = 0


def fetch_latest_data():
    """Fetch the latest behavioral data from the backend"""
    try:
        response = requests.get(f"{API_BASE_URL}/data?limit=1")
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


def trigger_interventions(overload_data):
    """Trigger interventions when cognitive overload is detected"""
    timestamp = datetime.now().isoformat()
    logger.warning(f"OVERLOAD DETECTED at {timestamp} - triggering agents")
    logger.warning(f"Behavioral Data: {overload_data}")
    
    # Triage emails and summarize Slack
    print("\nOVERLOAD DETECTED — triaging emails and summarizing Slack")
    logger.info("Fetching important emails and Slack messages during overload...")
    try:
        fetch_unread_emails()
        summarize_and_send_slack_messages()
    except Exception as e:
        logger.error(f"Error during intervention: {e}")
    
    # TODO: Implement other intervention triggers here
    # Examples:
    # - Send notification to user
    # - Pause non-essential notifications
    # - Suggest breaks
    # - Activate focus mode


def monitor_cognitive_load():
    """Main monitoring loop"""
    global previous_cognitive_load
    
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
                    print(f"⚠️ Still overloaded (confidence: {confidence:.2f})")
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
