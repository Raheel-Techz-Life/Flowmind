import os
import logging
from datetime import datetime
from dotenv import load_dotenv
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def _find_channel_id_by_name(client: WebClient, channel_name: str) -> str | None:
    cursor: str | None = None
    while True:
        resp = client.conversations_list(
            limit=200,
            cursor=cursor,
            exclude_archived=True,
            types="public_channel,private_channel",
        )
        for channel in resp.get("channels", []):
            if channel.get("name") == channel_name:
                return channel.get("id")

        cursor = (resp.get("response_metadata") or {}).get("next_cursor")
        if not cursor:
            return None


def fetch_recent_slack_messages(channel_name: str = "flowmind", limit: int = 5) -> list:
    """Fetch the most recent Slack messages from a channel and return as list."""

    load_dotenv()
    slack_bot_token = os.environ.get("SLACK_BOT_TOKEN")
    if not slack_bot_token:
        logger.error("SLACK_BOT_TOKEN not found. Ensure agents/.env contains it.")
        return []

    client = WebClient(token=slack_bot_token)

    try:
        channel_id = _find_channel_id_by_name(client, channel_name)
        if not channel_id:
            logger.error(
                f"Channel '{channel_name}' not found. "
                "Double-check the name and confirm the bot has channel read scopes."
            )
            return []

        history = client.conversations_history(channel=channel_id, limit=limit)
        messages = history.get("messages", [])
        if not messages:
            logger.info(f"No messages found in #{channel_name}.")
            return []

        print(f"--- Most Recent Messages from #{channel_name} ---")
        message_list = []
        for msg in messages:
            ts_raw = msg.get("ts")
            try:
                ts_pretty = datetime.fromtimestamp(float(ts_raw)).strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                ts_pretty = str(ts_raw)
            text = msg.get("text") or "[No text]"
            
            # Add to list (exclude bot messages)
            if "bot_id" not in msg:
                message_list.append({
                    "text": text,
                    "timestamp": ts_raw
                })
            
            print(f"Timestamp: {ts_pretty}")
            print(f"Message: {text}")
            print("-" * 40)
        print("--------------------------------------------")
        return message_list

    except SlackApiError as e:
        data = getattr(e.response, "data", None) or (e.response or {})
        err = (data or {}).get("error")
        needed = (data or {}).get("needed")
        provided = (data or {}).get("provided")

        logger.error(f"Slack API Error: {err}")
        if needed or provided:
            logger.error(f"Scopes needed: {needed}")
            logger.error(f"Scopes provided: {provided}")

        if err == "invalid_auth":
            logger.error("Your SLACK_BOT_TOKEN is invalid.")
        elif err == "missing_scope":
            logger.error("Token is missing required Slack OAuth scopes for this operation.")
        elif err == "not_allowed_token_type":
            logger.error("This token type is not allowed for this API method.")
        return []


def summarize_and_send_slack_messages() -> list:
    """Compatibility wrapper for older orchestrator imports - returns message list."""
    return fetch_recent_slack_messages(channel_name="flowmind", limit=5)


if __name__ == "__main__":
    fetch_recent_slack_messages(channel_name="flowmind", limit=5)
