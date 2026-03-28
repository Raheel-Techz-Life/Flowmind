import os
import logging
from datetime import datetime
from dotenv import load_dotenv
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

# Configure basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def fetch_recent_slack_messages():
    """
    Connects to Slack, fetches the 5 most recent messages from the 'general'
    channel, and prints each message's text and timestamp.
    """
    # Load environment variables from the .env file in the current directory
    load_dotenv()
    slack_bot_token = os.environ.get("SLACK_BOT_TOKEN")

    # Check if the token is available
    if not slack_bot_token:
        logging.error("SLACK_BOT_TOKEN not found. Please ensure a .env file with the token exists.")
        return

    # Initialize the Slack WebClient
    client = WebClient(token=slack_bot_token)
    channel_name = "general"
    channel_id = None

    try:
        # Find the channel ID for the specified channel name
        logging.info(f"Searching for channel: '{channel_name}'...")
        for result in client.conversations_list():
            if channel_id:
                break
            for channel in result["channels"]:
                if channel.get("name") == channel_name:
                    channel_id = channel["id"]
                    logging.info(f"Found channel '{channel_name}' with ID: {channel_id}")
                    break
        
        if not channel_id:
            logging.error(f"Channel '{channel_name}' not found. Please check the channel name or if the bot is in the channel.")
            return

        # Fetch the 5 most recent messages from the channel
        logging.info(f"Fetching the last 5 messages from channel '{channel_name}'...")
        history_result = client.conversations_history(channel=channel_id, limit=5)
        messages = history_result.get("messages", [])

        if not messages:
            logging.info("No messages found in the channel.")
            return

        print("\n--- Most Recent Messages from #general ---")
        for msg in messages:
            # Convert timestamp to a readable format
            ts = datetime.fromtimestamp(float(msg['ts'])).strftime('%Y-%m-%d %H:%M:%S')
            text = msg.get('text', '[No text content]')
            print(f"Timestamp: {ts}\nMessage: {text}\n" + "-"*20)
        print("------------------------------------------\n")

    except SlackApiError as e:
        # Handle API errors (e.g., invalid token, permissions issues)
        logging.error(f"Slack API Error: {e.response['error']}")
        if e.response['error'] == 'invalid_auth':
            logging.error("The SLACK_BOT_TOKEN is invalid. Please check your .env file.")

if __name__ == "__main__":
    fetch_recent_slack_messages()
