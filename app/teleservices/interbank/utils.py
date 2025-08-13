import re
import chardet
import email
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from email.header import decode_header
import pytz
from sqlalchemy.orm import Session
from app.config import Config
from app.teleservices.interbank.models import IbkNotification
from app.retail.models.bots import Bots

# zona horaria de peru
PERU_TZ = pytz.timezone("America/Lima")


# funciones de decodificacion
def decode_body(body):
    if body is None:
        return ""
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        detected_encoding = chardet.detect(body)["encoding"]
        if detected_encoding:
            return body.decode(detected_encoding, errors="ignore")
        else:
            return body.decode("latin-1", errors="ignore")


def get_subject(msg):
    subject = decode_header(msg["Subject"])[0][0]
    if isinstance(subject, bytes):
        try:
            subject = subject.decode()
        except UnicodeDecodeError:
            subject = subject.decode("latin-1")
    return subject


def get_body(msg):
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            content_disposition = str(part.get("Content-Disposition"))
            if content_type == "text/plain" and "attachment" not in content_disposition:
                return decode_body(part.get_payload(decode=True))
    else:
        return decode_body(msg.get_payload(decode=True))
    return ""


# funciones de procesamiento de datos
def extract_data(subject, body):
    if subject == "Constancia de Transferencia a terceros":
        soup = BeautifulSoup(body, 'html.parser')
        patterns = {
            'request_number': r'Número de solicitud:\s*(\d+)',
            'date': r'Fecha:\s*(\d{2}/\d{2}/\d{4})',
            'time': r'Hora:\s*(\d{1,2}:\d{2}\s*[AP]\.M\.)',
            'from': r'De:\s*([^\n\r]+)\s*Para:',
            'to': r'Para:\s*([^\n\r]+)\s*Cuenta de cargo:',
            'account_debit': r'Cuenta de cargo:\s*([^\n\r]+)\s*Cuenta de destino:',
            'account_destination': r'Cuenta de destino:\s*([^\n\r]+)\s*Estado:',
            'payment_status': r'Estado:\s*([^\n\r]+)\s*Monto:',
            'amount': r'Monto:\s*([^\n\r]+)\s*Para cualquier',
        }

        text_content = soup.get_text()
        data = {}
        for key, pattern in patterns.items():
            match = re.search(pattern, text_content)
            data[key] = match.group(1).strip() if match else None

        if data.get('date') and data.get('time'):
            try:
                normalized_date = f"{data['date']} {data['time']}".replace('A.M.', 'AM').replace('P.M.', 'PM')
                date_time = datetime.strptime(normalized_date, '%d/%m/%Y %I:%M %p')
                date_time = PERU_TZ.localize(date_time)
                formatted_date_time = date_time.strftime('%Y-%m-%d %H:%M:%S.%f0')
                offset = date_time.strftime('%z')
                offset_formatted = f"{offset[:3]}:{offset[3:]}"
                data['date_time'] = f"{formatted_date_time} {offset_formatted}"
            except ValueError as e:
                print(f"Error procesando la fecha y hora en Interbank: {e}")
                data['date_time'] = None

        if data.get('amount'):
            data['amount'] = float(re.sub(r'[^\d.]', '', data['amount']))

        return {
            'ordering_company': data.get('from'),
            'beneficiary': data.get('to'),
            'account_charge': data.get('account_debit'),
            'account_destination': data.get('account_destination'),
            'payment_status': data.get('payment_status'),
            'number_application': data.get('request_number'),
            'amount': data.get('amount'),
            'date_time': data.get('date_time'),
            'status': False,
            'created_at': datetime.now(PERU_TZ),
            'updated_at': datetime.now(PERU_TZ),
        }

    return None


# funciones de base de datos
def save_to_sql(table, data, session: Session):
    if any(v is None for v in data.values()):
        print(f"Error: Datos incompletos para insertar en {table}: {data}")
        return False

    try:
        new_registration = IbkNotification(**data)
        session.add(new_registration)
        session.commit()
        print(f"Registro insertado correctamente en la tabla {table}.")
        return True
    except Exception as e:
        session.rollback()
        print(f"Error al guardar en la tabla {table}: {e}")
        return False


# funciones para el manejo del correo
def search_recent_emails(mail):
    yesterday = (datetime.now() - timedelta(days=2)).strftime("%d-%b-%Y")
    afterday = (datetime.now() + timedelta(days=1)).strftime("%d-%b-%Y")
    search_criteria = f'(SINCE {yesterday} BEFORE {afterday})'
    status, messages = mail.search(None, search_criteria)
    return messages[0].split()


def process_mail(mail, email_id, conn):
    try:
        status, msg_data = mail.fetch(email_id, "(RFC822)")
        for response_part in msg_data:
            if isinstance(response_part, tuple):
                msg = email.message_from_bytes(response_part[1])
                subject = get_subject(msg)
                from_email = msg.get("From")
                body = get_body(msg)

                if "interbank" in from_email:
                    data = extract_data(subject, body)
                    if data:
                        # Intentar guardar en la base de datos
                        if save_to_sql("ibk_notifications", data, conn):
                            print(f"Correo de INTERBANK guardado: {subject}")
                            move_processed_mail(mail, email_id)  # Mover solo si se guarda correctamente
                            return True
                        else:
                            print(f"Error al guardar el correo en la base de datos: {subject}")
                            return False
    except Exception as e:
        print(f"Error procesando el correo {email_id}: {e}")

def move_processed_mail(mail, email_id):
    result = mail.copy(email_id, Config.CARPETA_PROCESADOS_TS)
    if result[0] == "OK":
        mail.store(email_id, "+FLAGS", "\\Deleted")


def update_bot_last_run(session):
    """Actualiza Bots"""
    bot = session.query(Bots).filter(Bots.id == 8).first()
    if bot:
        bot.last_run = datetime.now(pytz.timezone("America/Lima"))
        session.commit()