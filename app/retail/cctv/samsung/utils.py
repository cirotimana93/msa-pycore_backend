from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.auth.exceptions import RefreshError

from sqlalchemy.orm import Session

import os, re, base64, email.utils
from datetime import datetime, timedelta
import pytz
import json

##from app.retail.cctv.samsung.models import EventSamsung, EventSamsungStatus
from app.retail.models.event_samsung import *
from app.retail.models.bots import Bots

PERU_TZ = pytz.timezone("America/Lima")
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']
TOKEN_PATH = "data/token.json"  
CREDENTIALS_PATH = "data/credentials.json"   
IMAGENES_PATH = "data/attachments"

# ---------------- gmail auth ----------------
os.makedirs("data", exist_ok=True)

def setup_google_credentials():
    with open("data/credentials.json", "w") as f:
        f.write(os.getenv("GOOGLE_CREDENTIALS_JSON"))
    
    if not os.path.exists("data/token.json"):
        with open("data/token.json", "w") as f:
            f.write(os.getenv("GOOGLE_TOKEN_JSON"))
            
def get_service():
    setup_google_credentials()  # Asegura que los archivos existan
    
    try:
        creds = Credentials.from_authorized_user_file("data/token.json", SCOPES)
        creds.refresh(Request())
    except (FileNotFoundError, RefreshError):
        flow = InstalledAppFlow.from_client_secrets_file("data/credentials.json", SCOPES)
        creds = flow.run_local_server(port=0)
        with open("data/token.json", "w") as f:
            f.write(creds.to_json())
    
    return build('gmail', 'v1', credentials=creds)

            

# def get_service():
#     try:
#         creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
#         creds.refresh(Request())
#     except (FileNotFoundError, RefreshError):
#         if os.path.exists(TOKEN_PATH):
#             os.remove(TOKEN_PATH)
#         flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
#         creds = flow.run_local_server(port=0)
#         with open(TOKEN_PATH, 'w') as f:
#             f.write(creds.to_json())
#     return build('gmail', 'v1', credentials=creds)

# ---------------- gmail utils ----------------
def get_messages_in_date_range(service, today):
    start = (today - timedelta(days=7)).strftime("%Y-%m-%d")
    end = (today + timedelta(days=1)).strftime("%Y-%m-%d")
    query = f"after:{start} before:{end}"
    results = service.users().messages().list(userId='me', labelIds=['INBOX'], q=query).execute()
    print(f"Mensajes encontrados en el rango {start} - {end}: {results}")
    return results.get('messages', [])

def move_to_processed(service, message_id):
    try:
        labels = service.users().labels().list(userId='me').execute()
        processed_label = next((l['id'] for l in labels['labels'] if l['name'] == 'Processed'), None)
        if not processed_label:
            print("La etiqueta 'Processed' no existe.")
            return
        service.users().messages().modify(
            userId='me', id=message_id,
            body={'addLabelIds': [processed_label], 'removeLabelIds': ['INBOX']}
        ).execute()
        print(f"Correo {message_id} movido a 'Processed'.")
    except HttpError as e:
        print(f"Error al mover correo: {e}")
        
def get_today():
    return datetime.now(PERU_TZ).date()

# ---------------- extraccion ----------------
def adjust_date(date_str):
    parsed = email.utils.parsedate_tz(date_str)
    return datetime.fromtimestamp(email.utils.mktime_tz(parsed), tz=PERU_TZ) if parsed else None

def extract_sender(headers):
    return next((h['value'] for h in headers if h['name'] == 'From'), None)

def extract_date(headers):
    date_str = next((h['value'] for h in headers if h['name'] == 'Date'), None)
    return adjust_date(date_str) if date_str else None

def extract_store_name(sender):
    match = re.search(r"<([^>]+)>", sender)
    name = match.group(1) if match else "Tienda desconocida"
    return name.split()[1] if name.startswith("CECO") else name

def extract_body(payload):
    for part in payload.get('parts', []):
        if part['mimeType'] == 'text/plain':
            return base64.urlsafe_b64decode(part['body']['data']).decode("utf-8")
    return ""

def extract_data(body, date, sender):
    store = extract_store_name(sender)
    body_clean = re.sub(r"ID:\s+.+|MAC address:\s+[0-9A-Fa-f:-]+", "", body).strip()
    mac_match = re.search(r"MAC address:\s+([0-9A-Fa-f:-]+)", body)
    status_new = EventSamsungStatus.new

    return [{
        "name": store,
        "mac_address": mac_match.group(1) if mac_match else None,
        "event_name": body_clean,
        "event_time": date,
        "status": status_new,
        "observations": "",
        "attachment": "",
        "created_at": datetime.now(PERU_TZ),
        "updated_at": datetime.now(PERU_TZ),
        "inbox_date": date
    }]

# ---------------- DB ----------------
def insert_events(session: Session, events):
    try:
        for e in events:
            ext_id = None if len(e["name"]) > 4 else e["name"]
           
            session.add(EventSamsung(
                mac_address=e["mac_address"],
                event_name=e["event_name"],
                event_time=e["event_time"],
                status=e["status"],
                observations=e["observations"],
                attachment=e["attachment"],
                created_at=e["created_at"],
                updated_at=e["updated_at"],
                inbox_date=e["inbox_date"],
                external_id=ext_id
            ))
        session.commit()
        print(f"{len(events)} evento(s) insertado(s).")
    except Exception as ex:
        session.rollback()
        print(f"Error al insertar: {ex}")

# ---------------- logica principal ----------------
def process_mail(service, message, session, date):
    msg = service.users().messages().get(userId='me', id=message['id']).execute()
    headers = msg['payload']['headers']
    payload = msg['payload']

    shipping_date = extract_date(headers)
    sender = extract_sender(headers)
    body = extract_body(payload)
    events = extract_data(body, shipping_date, sender)

    for evento in events:
        if len(evento["name"]) == 4:
            insert_events(session, [evento])
            move_to_processed(service, message['id'])
        else:
            print(f"Formato inválido para tienda: {evento['name']}")
            
def update_bot_last_run(session):
    """Actualiza Bots"""
    bot = session.query(Bots).filter(Bots.id == 6).first()
    if bot:
        bot.last_run = datetime.now(pytz.timezone("America/Lima"))
        session.commit()
