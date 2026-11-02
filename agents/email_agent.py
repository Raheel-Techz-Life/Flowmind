#!/usr/bin/env python3
"""
Flowmind Email Agent - Gmail Integration
Fetches unread emails from Gmail and displays subject, sender, and snippet.
Uses OAuth2 authentication with google-auth-oauthlib.
"""

import os
import json
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Gmail API scope
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']
# Use script-relative paths so the agent works regardless of the working directory
_AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
CREDENTIALS_FILE = os.path.join(_AGENT_DIR, 'credentials.json')
TOKEN_FILE = os.path.join(_AGENT_DIR, 'token.json')


def get_gmail_service():
    """Authenticate and return Gmail API service"""
    creds = None
    
    # Load existing token
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    
    # Refresh or create new credentials
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    elif not creds or not creds.valid:
        if os.path.exists(CREDENTIALS_FILE):
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE, SCOPES)
            # run_local_server opens browser for OAuth2 consent
            creds = flow.run_local_server(port=0)
        else:
            print("\n" + "="*70)
            print("ERROR: credentials.json not found!")
            print("="*70)
            print("\nTo use the Email Agent, you need Gmail API credentials:")
            print("1. Go to: https://console.cloud.google.com/apis/credentials")
            print("2. Create OAuth 2.0 credentials for a Desktop application")
            print("3. Download the credentials JSON and save as 'credentials.json' in this folder")
            print("4. Run this script again\n")
            raise FileNotFoundError("credentials.json required")
    
    # Save the credentials for next run
    with open(TOKEN_FILE, 'w') as token:
        token.write(creds.to_json())
    
    return build('gmail', 'v1', credentials=creds)


def get_email_snippet(message, service):
    """Get the email snippet (preview text)"""
    try:
        # Try to get snippet from message list response
        if 'snippet' in message:
            return message['snippet']
        
        # Otherwise get from full message
        msg_id = message['id']
        msg = service.users().messages().get(userId='me', id=msg_id, format='full').execute()
        return msg.get('snippet', 'No preview available')
    except Exception as e:
        return f'Error getting snippet: {str(e)}'


def get_email_headers(message, service):
    """Get sender and subject from message"""
    try:
        msg_id = message['id']
        msg = service.users().messages().get(
            userId='me',
            id=msg_id,
            format='metadata',
            metadataHeaders=['Subject', 'From']
        ).execute()
        
        headers = msg['payload'].get('headers', [])
        subject = 'No Subject'
        sender = 'Unknown'
        
        for header in headers:
            if header['name'] == 'Subject':
                subject = header['value']
            elif header['name'] == 'From':
                sender = header['value']
        
        return subject, sender
    except Exception as e:
        return f'Error: {str(e)}', 'Unknown'


def fetch_unread_emails():
    """Fetch 10 most recent unread emails and return as list"""
    try:
        service = get_gmail_service()
        print("\nConnected to Gmail API\n")
        
        # Query for unread emails
        results = service.users().messages().list(
            userId='me',
            q='is:unread',
            maxResults=10
        ).execute()
        
        messages = results.get('messages', [])
        
        if not messages:
            print("No unread emails found.\n")
            return []
        
        print(f"Found {len(messages)} unread email(s):\n")
        print("="*70)
        
        email_list = []
        for i, message in enumerate(messages, 1):
            msg_id = message['id']
            
            # Get full message for headers and snippet
            msg = service.users().messages().get(
                userId='me',
                id=msg_id,
                format='full'
            ).execute()
            
            # Extract headers
            headers = msg['payload'].get('headers', [])
            subject = 'No Subject'
            sender = 'Unknown'
            
            for header in headers:
                if header['name'] == 'Subject':
                    subject = header['value']
                elif header['name'] == 'From':
                    sender = header['value']
            
            # Get snippet
            snippet = msg.get('snippet', 'No preview available')
            
            # Add to list
            email_list.append({
                'subject': subject,
                'from': sender,
                'preview': snippet
            })
            
            # Print email info
            print(f"\n{i}. Subject: {subject}")
            print(f"   From: {sender}")
            print(f"   Preview: {snippet}\n")
        
        print("="*70 + "\n")
        return email_list
    
    except HttpError as error:
        print(f"Gmail API error: {error}")
        return []
    except FileNotFoundError as e:
        print(f"Setup required: {e}")
        return []
    except Exception as e:
        print(f"Error: {e}")
        return []


if __name__ == "__main__":
    import sys
    
    print("\n" + "="*70)
    print("Flowmind Email Agent - Gmail Unread Emails")
    print("="*70)
    
    fetched_emails = fetch_unread_emails()

