import os
import uuid
from datetime import datetime, timezone, timedelta
import email
from email.header import decode_header
import re
import pytz
from sqlalchemy.orm import Session
##from app.retail.cctv.hv.models import EventHV, EventHVStatus
from app.retail.models.event_hv import *
from app.config import Config
from app.retail.models.bots import Bots

PERU_TZ = pytz.timezone("America/Lima")

# ========================== FUNCIONES PARA DECODIFICAR Y FORMATEAR ==========================

# decodifica correctamente un encabezado de correo electronico
def process_header(header):
    decoded_string = ""
    try:
        decoded_parts = decode_header(header)
        for part, encoding in decoded_parts:
            if isinstance(part, bytes):
                if encoding is None:
                    decoded_string += part.decode('utf-8', errors='replace')
                else:
                    try:
                        decoded_string += part.decode(encoding, errors='replace')
                    except LookupError:
                        decoded_string += part.decode('utf-8', errors='replace')
            else:
                decoded_string += part
    except Exception as e:
        print(f"error al decodificar el encabezado '{header}': {e}")
        decoded_string = header
    return decoded_string

# intenta extraer la fecha original de recepcion del correo
def get_actual_date(msg):
    received_lines = msg.get_all("Received")
    if not received_lines:
        return None

    for line in received_lines:
        match = re.search(r'\w{3}, \d{2} \w{3} \d{4} \d{2}:\d{2}:\d{2} [+-]\d{4}', line)
        if match:
            return match.group(0)

    return None

# adapta la fecha al formato utilizado por sql server
def normalize_event_time(event_time):
    event_time_str = event_time.strftime('%Y-%m-%d %H:%M:%S')  
    event_time_str += '.0000000'  
    event_time_str += f" {event_time.strftime('%z')[:3]}:00" 
    return event_time_str

# convierte un string de fecha en objeto datetime considerando zona horaria
def format_date(date_str, shipping_date):
    time_zone = timezone(timedelta(hours=-5))  # lima
    try:
        date = datetime.strptime(date_str, "%Y-%m-%d, %H:%M:%S")
    except ValueError:
        try:
            date = datetime.strptime(date_str, "%a, %d %b %Y %H:%M:%S %z") 
        except ValueError:
            date = datetime.strptime(shipping_date, "%a, %d %b %Y %H:%M:%S %z").astimezone(time_zone)
        else:
            date = date.astimezone(time_zone) 
    else:
        date = date.replace(tzinfo=time_zone) 
    return date

# ========================== FUNCIONES PARA ADJUNTOS Y DATOS ==========================

# guarda el primer archivo .jpg adjunto en la ruta especificada
def save_attachment(msg, folder_path=r"data\attachments"):  #####--> cambiar la ruta en produccion  
    
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))  # raiz del proyecto
    folder_path = os.path.join(project_root, folder_path)
     
    saved_text = ""  
    for part in msg.walk():
        if part.get_content_disposition() == "attachment" and part.get_filename():
            filename = part.get_filename()
            if filename.lower().endswith(".jpg"):
                new_name = f"{uuid.uuid4()}-{filename}"
                saved_path = os.path.join(folder_path, new_name)
                print(f"guardado en : {saved_path}")
                with open(saved_path, "wb") as f:
                    f.write(part.get_payload(decode=True))
                saved_text = f'[{{"filename":"{new_name}"}}]'
                break 
    return saved_text

# extrae datos del contenido del correo
def extract_data(body, subject, sender, shipping_date, event_date, msg):
    data = {}
    name_match = re.match(r'\"(.+?)\"', sender)
    
    data["name"] = name_match.group(1) if name_match else sender.split("<")[0].strip()
    event_test = "test" in subject.lower()
    
    if event_test != True:
        data["event_type"] = re.search(r"EVENT TYPE:\s+(.+)", body).group(1) if re.search(r"EVENT TYPE:\s+(.+)", body) else None
        data["event_time"] = format_date(event_date, event_date)
        data["dvr_name"] = re.search(r"DVR NAME:\s+(.+)", body).group(1) if re.search(r"DVR NAME:\s+(.+)", body) else "null"
        data["dvr_serial_number"] = re.search(r"DVR S/N:\s+(.+)", body).group(1) if re.search(r"DVR S/N:\s+(.+)", body) else "null"
        data["camera_name"] = re.search(r"CAMERA NAME\(NUM\):\s+(.+)", body).group(1) if re.search(r"CAMERA NAME\(NUM\):\s+(.+)", body) else "null"
        data["message"] = body
        data["attachment"] = [] 
        data["inbox_date"] = format_date(shipping_date, shipping_date)

    data["created_at"] = datetime.now(PERU_TZ)
    data["updated_at"] = datetime.now(PERU_TZ)
    return data

# ========================== INSERCION DE EVENTOS ==========================

# crea e inserta el evento en la base de data
def insert_event(session: Session, data, msg):
    try:
        routes_attachments = save_attachment(msg)
        data["attachment"] = routes_attachments
        ext_id = data["name"] if len(data["name"]) <= 4 else None
        status_new = EventHVStatus.new

        new_event = EventHV(
            event_type=data["event_type"],
            event_time=data["event_time"],
            dvr_name=data["dvr_name"],
            dvr_serial_number=data["dvr_serial_number"],
            camera_name=data["camera_name"],
            status = status_new,
            created_at=data["created_at"],
            updated_at=data["updated_at"],
            attachment=routes_attachments,
            inbox_date=data.get("inbox_date"),
            external_id=ext_id
        )

        session.add(new_event)
        session.commit()
        print("evento insertado exitosamente en event_hv.")
        return True

    except Exception as e:
        print(f"error al insertar el evento en postgresql: {e}")
        session.rollback()
        return False

# ========================== MANEJO DE CORREOS ==========================

# obtiene los ids de correos en un rango de fechas (ayer, hoy, manana)
def get_emails_in_range(mail):
    today = datetime.now()
    start = (today - timedelta(days=2)).strftime("%d-%b-%Y")
    end = (today + timedelta(days=1)).strftime("%d-%b-%Y")
    result, data = mail.search(None, f'SINCE {start} BEFORE {end}')
    return data[0].split() if result == "OK" else []

# obtiene el mensaje completo de un correo a partir de su id
def get_message(mail, email_id):
    _, msg_data = mail.fetch(email_id, "(RFC822)")
    for part in msg_data:
        if isinstance(part, tuple):
            return email.message_from_bytes(part[1])
    return None

# procesa un correo individual, extrayendo informacion y adjuntos
def process_mail(msg):
    sender = process_header(msg.get("From", "desconocido"))
    subject = process_header(msg.get("Subject", "(sin asunto)"))
    event_date = msg.get("Date")
    shipping_date = get_actual_date(msg) or event_date

    body = extract_body(msg)
    data = extract_data(body, subject, sender, shipping_date, event_date, msg)
    data["attachment"] = save_attachment(msg)
    return data

# extrae el cuerpo de un correo
def extract_body(msg):
    if msg.is_multipart():
        return "".join(
            part.get_payload(decode=True).decode(errors="replace")
            for part in msg.walk() if part.get_content_type() == "text/plain"
        )
    return msg.get_payload(decode=True).decode(errors="replace")

# mueve el correo a la carpeta de procesados
def move_mail_to_processed(mail, email_id):
    mail.copy(email_id, Config.CARPETA_PROCESADOS)
    mail.store(email_id, "+FLAGS", "\\Deleted")
    
    
def update_bot_last_run(session):
    """Actualiza Bots"""
    bot = session.query(Bots).filter(Bots.id == 5).first()
    if bot:
        bot.last_run = datetime.now(pytz.timezone("America/Lima"))
        session.commit()
