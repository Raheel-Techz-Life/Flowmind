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
ALERT_COOLDOWN = 300  # PRODUCTION: 300 (5 min) | TESTING: change to 30
last_alert_time = 0   # Initialize global timestamp

# State tracking for overload events
previous_cognitive_load = 0


def fetch_latest_data():
    """Fetch the latest behavioral data from the backend (all fields including v2 signals)"""
    try:
        response = requests.get('http://127.0.0.1:8001/data?limit=1&skip=0&order=desc')
        if response.status_code == 200:
            data = response.json()
            if data.get('data') and len(data['data']) > 0:
                r = data['data'][0]
                return {
                    # Original 5
                    'keystrokes':         r.get('keystrokes', 0),
                    'scroll_speed':       r.get('scroll_speed', 0.0),
                    'mouse_idle_time':    r.get('mouse_idle_time', 0),
                    'tab_switches':       r.get('tab_switches', 0),
                    'tab_active':         r.get('tab_active', True),
                    # v2 signals
                    'tab_switch_rate':    r.get('tab_switch_rate', 0.0),
                    'scroll_entropy':     r.get('scroll_entropy', 0.0),
                    'idle_ratio':         r.get('idle_ratio', 0.0),
                    'dwell_time_mean':    r.get('dwell_time_mean', 0.0),
                    'dwell_variance':     r.get('dwell_variance', 0.0),
                    'back_nav_rate':      r.get('back_nav_rate', 0.0),
                    'click_burst_count':  r.get('click_burst_count', 0),
                    'copy_paste_rate':    r.get('copy_paste_rate', 0.0),
                    'domain_type':        r.get('domain_type', 'general'),
                    'hour_of_day':        r.get('hour_of_day', 0),
                    'session_length_min': r.get('session_length_min', 0.0),
                    'domain_diversity':   r.get('domain_diversity', 0),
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


def run_agents_and_save():
    """Execute email and Slack agents, save results to backend"""
    success = False
    try:
        print("📧 Running email triage...")
        emails = fetch_unread_emails()
        email_count = len(emails) if emails else 0
        print(f"   ✓ Fetched {email_count} emails")
        logger.info(f"Email agent returned: {email_count} emails")

        print("💬 Running Slack summary...")
        slack = summarize_and_send_slack_messages()
        slack_count = len(slack) if slack else 0
        print(f"   ✓ Fetched {slack_count} Slack messages")
        logger.info(f"Slack agent returned: {slack_count} messages")

        # Store results for dashboard
        payload = {
            "emails": emails if emails else [],
            "slack": slack if slack else [],
            "timestamp": datetime.now().isoformat()
        }
        response = requests.post('http://127.0.0.1:8001/triage-report', json=payload)
        if response.ok:
            print(f"✅ Results saved to dashboard: {email_count} emails, {slack_count} Slack messages")
            logger.info(f"✅ Triage report posted - Emails: {email_count}, Slack: {slack_count}")
            success = True
        else:
            print(f"⚠️ Backend returned {response.status_code}: {response.text}")
            logger.error(f"Backend error saving triage report: {response.status_code}")
    except Exception as e:
        logger.error(f"❌ Error running agents: {e}")
        print(f"❌ Error during agent execution: {e}")
    finally:
        # Always reset HITL state — even if agents crashed or backend returned error
        try:
            requests.post('http://127.0.0.1:8001/hitl-complete', timeout=5)
            logger.info("HITL workflow marked as complete (state → IDLE)")
        except Exception as e:
            logger.warning(f"Failed to mark HITL complete: {e}")
    return success


def wait_for_user_approval(timeout=60):
    """
    Polls the backend to see if the user clicked 'Allow' in the Chrome notification.
    
    ### Returns:
    - True if user approved intervention
    - False if user dismissed or timeout occurred
    """
    print(f"⏳ Waiting up to {timeout}s for HITL approval (extension polling every 3s)...")
    logger.info(f"Polling HITL status for {timeout} seconds...")
    start_time = time.time()
    last_log_time = start_time
    
    while time.time() - start_time < timeout:
        try:
            # Poll the GET endpoint for HITL status
            response = requests.get(f"{API_BASE_URL}/get-hitl-status")
            if response.status_code == 200:
                data = response.json()
                state = data.get("state")
                
                # Log status every 10 seconds to reduce spam
                if time.time() - last_log_time >= 10:
                    elapsed = int(time.time() - start_time)
                    print(f"   [+{elapsed}s] Waiting... (current state: {state})")
                    last_log_time = time.time()
                
                if state == "HITL_APPROVED":
                    print("✅ User APPROVED the intervention. Running agents...")
                    logger.info("HITL_APPROVED: User approved - executing agents")
                    run_agents_and_save()
                    return True
                    
                elif state == "HITL_DISMISSED":
                    print("🚫 User DISMISSED the intervention.")
                    logger.info("HITL_DISMISSED: User dismissed intervention")
                    # Reset state to IDLE so dashboard and next cycle start clean
                    try:
                        requests.post(f"{API_BASE_URL}/hitl-complete")
                    except Exception:
                        pass
                    return False
            
        except Exception as e:
            logger.warning(f"⚠️ Error polling HITL status: {e}")
        
        time.sleep(2)  # Check every 2 seconds to avoid spamming backend
    
    print(f"⏰ HITL Timeout: No response after {timeout}s, assuming dismissal.")
    logger.info("HITL timeout: No user response, assuming dismissal")
    # Reset backend state so hitl.js clears the notification and next cycle can trigger
    try:
        requests.post(f"{API_BASE_URL}/hitl-complete")
        logger.info("HITL timeout — backend state reset to IDLE")
    except Exception as e:
        logger.warning(f"Failed to reset HITL state after timeout: {e}")
    return False


def trigger_interventions(overload_data):
    """Trigger interventions when cognitive overload is detected"""
    timestamp = datetime.now().isoformat()
    print(f"\n🚨 OVERLOAD DETECTED at {timestamp}")
    print(f"   Behavioral Data: {overload_data}")
    logger.warning(f"OVERLOAD DETECTED - triggering HITL workflow")
    logger.warning(f"Data: Keystrokes={overload_data.get('keystrokes')}, Idle={overload_data.get('mouse_idle_time')}s, Switches={overload_data.get('tab_switches')}")
    
    # Step 1: Notify backend of overload
    print("\n[Step 1] Sending OVERLOAD_DETECTED to backend...")
    try:
        response = requests.post('http://127.0.0.1:8001/hitl-response', json={
            "type": "OVERLOAD_DETECTED",
            "timestamp": timestamp,
            "userResponse": "pending"
        })
        if response.ok:
            print("   ✓ Backend notified - state should now be PENDING")
            logger.info("Backend notified of overload")
        else:
            print(f"   ✗ Backend error {response.status_code}")
            logger.error(f"Failed to notify backend: {response.status_code}")
            return
    except Exception as e:
        print(f"   ✗ Failed to notify backend: {e}")
        logger.error(f"Failed to notify backend: {e}")
        return
    
    # Step 2: Wait for Chrome extension to show notification and user to respond
    print("\n[Step 2] Extension will now poll /get-hitl-status and show Chrome notification")
    print("         User will see notification with Allow/Dismiss buttons")
    print("         Orchestrator polling for user response...\n")
    
    approved = wait_for_user_approval(timeout=60)
    
    if not approved:
        print("\n❌ HITL workflow completed: User dismissed or timeout")
        logger.info("HITL workflow: intervention not approved")
    else:
        print("\n✅ HITL workflow completed: Results sent to dashboard")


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
            stress_score   = prediction.get('stress_score', 0)
            pattern        = prediction.get('pattern', 'Unknown')
            confidence     = prediction.get('confidence', 0)
            current_time   = time.time()

            # Log stress score and pattern on every cycle
            icon = "🚨" if cognitive_load == 1 else "✅"
            print(f"{icon} Stress Score: {stress_score}/100 — {pattern} (confidence: {confidence:.2f})")
            logger.info(f"Stress Score: {stress_score}/100 — {pattern}")

            # Trigger HITL only when cognitive_load == 1 (stress_score > 50)
            if cognitive_load == 1:
                time_since_last = current_time - last_alert_time

                if previous_cognitive_load == 0 and time_since_last > ALERT_COOLDOWN:
                    print(f"🚨 OVERLOAD DETECTED ({pattern}, score={stress_score}) — triggering agents")
                    trigger_interventions(behavioral_data)
                    last_alert_time = current_time

                elif previous_cognitive_load == 0 and time_since_last <= ALERT_COOLDOWN:
                    mins_left = round((ALERT_COOLDOWN - time_since_last) / 60, 1)
                    print(f"⚠️ {pattern} (score={stress_score}), but in cooldown ({mins_left}m left)")

                else:
                    logger.debug(f"Persistence of overload state — {pattern} ({stress_score}/100)")
            else:
                if previous_cognitive_load == 1:
                    print(f"✅ Stress reduced — now {pattern} ({stress_score}/100)")
                    logger.info("Cognitive load returned to normal")
                logger.info(f"Normal — keystrokes={behavioral_data['keystrokes']}, "
                            f"idle={behavioral_data['mouse_idle_time']}s, "
                            f"tab_switch_rate={behavioral_data.get('tab_switch_rate', 0)}, "
                            f"domain={behavioral_data.get('domain_type', 'general')}")
            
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
