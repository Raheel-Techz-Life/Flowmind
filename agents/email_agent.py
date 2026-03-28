#!/usr/bin/env python3
"""
Flowmind Email Agent - Gmail Integration
Fetches important unread emails from Gmail and filters them by importance or known senders.
Integrates with Flowmind to help users manage email during high cognitive load.
"""

import os
import pickle
import logging
from google.auth.transport.requests import Request
from google.oauth2.service_account import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials as UserCredentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import base64
from email.mime.text import MIMEText

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('email_agent.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

# Gmail API configuration
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']
CREDENTIALS_FILE = 'credentials.json'
TOKEN_FILE = 'token.pickle'

# Known senders (add important email addresses here)
KNOWN_SENDERS = {
    # Example: 'boss@company.com', 'team@company.com'
}


def get_gmail_service():
    """Authenticate and return Gmail API service"""
    creds = None
    
    # Load existing token
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'rb') as token:
            creds = pickle.load(token)
    
    # Refresh or create new credentials
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    elif not creds or not creds.valid:
        if os.path.exists(CREDENTIALS_FILE):
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        else:
            logger.error("credentials.json not found. Please authenticate with Gmail API.")
            raise FileNotFoundError(
                "credentials.json required. Visit https://console.cloud.google.com/apis/credentials "
                "to create OAuth 2.0 credentials for a Desktop application."
            )
    
    # Save the credentials for the next run
    with open(TOKEN_FILE, 'wb') as token:
        pickle.dump(creds, token)
    
    return build('gmail', 'v1', credentials=creds)


def parse_email_address(email_string):
    """Extract email address from 'Name <email@domain.com>' format"""
    if '<' in email_string and '>' in email_string:
        return email_string.split('<')[1].split('>')[0]
    return email_string


def get_email_header(headers, name):
    """Extract specific header from email headers"""
    for header in headers:
        if header['name'] == name:
            return header['value']
    return 'Unknown'


def is_important_email(message, service):
    """Check if email is marked as important (starred) or from known sender"""
    try:
        # Check if email is starred (has STARRED label)
        labels = message.get('labelIds', [])
        is_starred = 'STARRED' in labels
        
        # Get email headers
        headers = message['payload'].get('headers', [])
        sender = get_email_header(headers, 'From')
        sender_email = parse_email_address(sender)
        
        # Check if from known sender
        is_known = sender_email.lower() in {s.lower() for s in KNOWN_SENDERS}
        
        return is_starred or is_known, sender, sender_email
    except Exception as e:
        logger.error(f"Error checking email importance: {e}")
        return False, "Unknown", "unknown@example.com"


def fetch_important_emails(max_results=10):
    """Fetch recent unread emails and filter for important ones"""
    try:
        service = get_gmail_service()
        logger.info("Connected to Gmail API")
        
        # Query for unread emails
        query = 'is:unread'
        results = service.users().messages().list(
            userId='me',
            q=query,
            maxResults=max_results,
            fields='messages(id, labelIds, payload(headers))'
        ).execute()
        
        messages = results.get('messages', [])
        logger.info(f"Found {len(messages)} unread emails")
        
        if not messages:
            logger.info("No unread emails found")
            return []
        
        important_emails = []
        
        for message in messages:
            msg_id = message['id']
            
            # Get full message to check headers
            msg = service.users().messages().get(
                userId='me',
                id=msg_id,
                format='full'
            ).execute()
            
            is_important, sender, sender_email = is_important_email(msg, service)
            
            if is_important:
                headers = msg['payload'].get('headers', [])
                subject = get_email_header(headers, 'Subject')
                
                email_info = {
                    'id': msg_id,
                    'subject': subject,
                    'sender': sender,
                    'sender_email': sender_email,
                    'starred': 'STARRED' in msg.get('labelIds', []),
                    'from_known': sender_email.lower() in {s.lower() for s in KNOWN_SENDERS}
                }
                
                important_emails.append(email_info)
        
        logger.info(f"Found {len(important_emails)} important/starred emails")
        return important_emails
    
    except HttpError as error:
        logger.error(f"Gmail API error: {error}")
        return []
    except FileNotFoundError as e:
        logger.error(f"Authentication error: {e}")
        return []
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return []


def print_important_emails():
    """Fetch and display important emails"""
    print("\n" + "="*70)
    print("Flowmind Email Agent - Important Emails")
    print("="*70 + "\n")
    
    important_emails = fetch_important_emails(max_results=10)
    
    if not important_emails:
        print("No important or starred emails found.")
        print("\nTo mark emails as important:")
        print("  - Star emails in Gmail")
        print("  - Add sender emails to KNOWN_SENDERS in email_agent.py")
        return
    
    print(f"Found {len(important_emails)} important email(s):\n")
    
    for i, email in enumerate(important_emails, 1):
        status = []
        if email['starred']:
            status.append("STARRED")
        if email['from_known']:
            status.append("KNOWN SENDER")
        
        print(f"{i}. Subject: {email['subject']}")
        print(f"   From: {email['sender']}")
        print(f"   Email: {email['sender_email']}")
        if status:
            print(f"   Status: {', '.join(status)}")
        print()
    
    logger.info(f"Displayed {len(important_emails)} important emails")


def setup_gmail_api():
    """Interactive setup for Gmail API credentials"""
    print("\n" + "="*70)
    print("Flowmind Email Agent - Gmail API Setup")
    print("="*70 + "\n")
    
    print("To use the Email Agent, you need to set up Gmail API credentials:\n")
    print("1. Go to: https://console.cloud.google.com/apis/credentials")
    print("2. Create OAuth 2.0 credentials for a Desktop application")
    print("3. Download the credentials and save as 'credentials.json' in this folder")
    print("4. Run this script again to authenticate\n")
    
    print("The first run will open a browser to authorize access to your Gmail.")
    print("Your credentials will be stored securely in token.pickle\n")


def add_known_sender(email_address):
    """Add a sender to the known senders list"""
    KNOWN_SENDERS.add(email_address.lower())
    logger.info(f"Added {email_address} to known senders")
    return f"Added {email_address} as a known sender"


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == 'setup':
        setup_gmail_api()
    else:
        try:
            print_important_emails()
        except KeyboardInterrupt:
            print("\n\nEmail Agent stopped by user.")
            logger.info("Email Agent stopped by user")
