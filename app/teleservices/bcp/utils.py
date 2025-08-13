import re
import chardet
from datetime import datetime, timedelta
import pytz
from sqlalchemy.orm import Session
from app.teleservices.bcp.models import BcpNotification
from app.config import Config
import email
from email.header import decode_header
from app.retail.models.bots import Bots

PERU_TZ = pytz.timezone("America/Lima")

def force_utf8_clean(value):
    if isinstance(value, bytes):
        detected = chardet.detect(value)
        encoding = detected['encoding'] or 'latin-1'
        return value.decode(encoding, errors='replace')
    elif isinstance(value, str):
        return value.encode('utf-8', errors='replace').decode('utf-8', errors='replace')
    return value

def decode_body(body):
    if body is None:
        return ""
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        detected_encoding = chardet.detect(body)["encoding"]
        return body.decode(detected_encoding or "latin-1", errors="replace")

def clean_data_dict(data):
    return {
        k: force_utf8_clean(v) if isinstance(v, str) else v
        for k, v in data.items()
    }

def save_to_sql(table, data, session: Session):
    data = clean_data_dict(data)
    try:
        new_registration = BcpNotification(**data)
        session.add(new_registration)
        session.commit()
        print(f" Registro insertado correctamente en la tabla {table}.")
        return True
    except Exception as e:
        session.rollback()
        print(f" Error al guardar en la tabla {table}: {e}")
        return False

def extract_data(subject, body):
    if subject.strip() == "Transferencia a su favor desde":
        patterns = {
            'operation_type': r'Tipo de operación\s+([^\n\r]+)\s+Fecha',
            'operation_number': r'Número de operación\s+(\d+)',
            'date_time': r'Fecha y hora\s+(\d{2}/\d{2}/\d{4}\s+-\s+\d{1,2}:\d{2}\s+[ap]\. m\.)',
            'ordering_company': r'Empresa ordenante\s+([^\n\r]+)\s+Cuenta',
            'origin_account': r'Cuenta\s+([\d\-X]+)\s+Tipo de cuenta',
            'beneficiary': r'Beneficiario\s+([^\n\r]+)\s+Cuenta',
            'destination_account': r'Cuenta\s+([\d\-X]+)\s+Monto',
            'amount': r'Monto\s+S/ ([\d,.]+)',
        }

        data = {}
        for key, pattern in patterns.items():
            match = re.search(pattern, body)
            data[key] = match.group(1).strip() if match else None

        if data.get('date_time'):
            try:
                norm = data['date_time'].replace('a. m.', '').replace('p. m.', '').strip()
                dt = datetime.strptime(norm, '%d/%m/%Y - %H:%M')
                dt = PERU_TZ.localize(dt)
                formatted = dt.strftime('%Y-%m-%d %H:%M:%S.%f0')
                offset = dt.strftime('%z')
                data['date_time'] = f"{formatted} {offset[:3]}:{offset[3:]}"
            except ValueError as e:
                print(f"Error procesando fecha: {e}")
                data['date_time'] = None

        if data.get('amount'):
            data['amount'] = float(data['amount'].replace(',', ''))

        return {
            'operation_type': data.get('operation_type'),
            'date_time': data.get('date_time'),
            'operation_number': data.get('operation_number'),
            'ordering_company': data.get('ordering_company'),
            'account_charge': data.get('origin_account'),
            'beneficiary': data.get('beneficiary'),
            'account_destination': data.get('destination_account'),
            'amount': data.get('amount'),
            'status': False,
            'created_at': datetime.now(PERU_TZ),
            'updated_at': datetime.now(PERU_TZ),
        }
    return None

def search_recent_emails(mail):
    yesterday = (datetime.now() - timedelta(days=2)).strftime("%d-%b-%Y")
    afterday = (datetime.now() + timedelta(days=1)).strftime("%d-%b-%Y")
    search_criteria = f'(SINCE {yesterday} BEFORE {afterday})'
    print(f"Criterio de búsqueda: {search_criteria}")
    status, messages = mail.search(None, search_criteria)
    print(f"status:{status}")
    return messages[0].split() if status == "OK" and messages[0] else []

def process_mail(mail, email_id, conn):
    try:
        status, msg_data = mail.fetch(email_id, "(RFC822)")
        for response_part in msg_data:
            if isinstance(response_part, tuple):
                msg = email.message_from_bytes(response_part[1])
                subject = get_subject(msg)
                from_email = msg.get("From")
                body = get_body(msg)
                if "notificacionesbcp" in from_email:
                    data = extract_data(subject, body)
                    if data and save_to_sql("bcp_notifications", data, conn):
                        print(f"Correo de BCP guardado: {subject}")
                        move_processed_mail(mail, email_id)
    except Exception as e:
        print(f"Error procesando el correo {email_id}: {e}")

def move_processed_mail(mail, email_id):
    result = mail.copy(email_id, Config.CARPETA_PROCESADOS_TS)
    if result[0] == "OK":
        mail.store(email_id, "+FLAGS", "\\Deleted")

def get_subject(msg):
    subject = decode_header(msg["Subject"])[0][0]
    if isinstance(subject, bytes):
        try:
            return subject.decode("utf-8")
        except:
            return subject.decode("latin-1", errors="replace")
    return subject

def get_body(msg):
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain" and "attachment" not in str(part.get("Content-Disposition")):
                return decode_body(part.get_payload(decode=True))
    else:
        return decode_body(msg.get_payload(decode=True))
    return ""

def update_bot_last_run(session):
    """Actualiza Bots"""
    bot = session.query(Bots).filter(Bots.id == 7).first()
    if bot:
        bot.last_run = datetime.now(pytz.timezone("America/Lima"))
        session.commit()