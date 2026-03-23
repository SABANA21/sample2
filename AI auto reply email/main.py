from rag import generate_reply
import base64
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from email.utils import parseaddr

# Permission to read Gmail
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

# Step 1: Login using credentials.json
flow = InstalledAppFlow.from_client_secrets_file(
    'credentials.json',
    SCOPES
)

creds = flow.run_local_server(port=0)

# Step 2: Connect to Gmail
service = build('gmail', 'v1', credentials=creds)

# Step 3: Get unread emails
results = service.users().messages().list(
    userId='me',
    q='is:unread',
    maxResults=3
).execute()

messages = results.get('messages', [])

if not messages:
    print("No unread emails")
else:
    for msg_item in messages:

        message = service.users().messages().get(
            userId='me',
            id=msg_item['id'],
            format='metadata',
            metadataHeaders=['Subject', 'From']
        ).execute()

        headers = message['payload']['headers']

        subject = ""
        sender = ""

        for header in headers:
            if header['name'] == 'Subject':
                subject = header['value']
            if header['name'] == 'From':
                sender = parseaddr(header['value'])[1]

        print("DEBUG Sender:", sender)
        print("DEBUG Subject:", subject)

        full_message = service.users().messages().get(
            userId='me',
            id=msg_item['id'],
            format='full'
        ).execute()

        payload = full_message['payload']

        body = ""

        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    body_data = part['body'].get('data')
                    if body_data:
                        body = base64.urlsafe_b64decode(body_data).decode('utf-8')
                        break
        else:
            body_data = payload['body'].get('data')
            if body_data:
                body = base64.urlsafe_b64decode(body_data).decode('utf-8')

        print("\nNew Email:")
        print("Subject:", subject)
        print("Body:", body)

        email_text = f"Subject: {subject}\n\nBody:\n{body}"
        reply =generate_reply(email_text)

        from email.message import EmailMessage

        msg = EmailMessage()
        msg["To"] = sender
        msg["Subject"] = "Re: " + subject
        msg.set_content(reply)

        raw_message = base64.urlsafe_b64encode(
            msg.as_bytes()
        ).decode()

        service.users().messages().send(
            userId="me",
            body={"raw": raw_message}
        ).execute()
        print("Reply sent ✅")

        # Mark email as read
        service.users().messages().modify(
            userId='me',
            id=msg_item['id'],
            body={'removeLabelIds': ['UNREAD']}
        ).execute()

        print("Marked as read ✅")