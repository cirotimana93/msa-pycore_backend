from app.common.database import get_ts_session, get_dts_session
import imaplib
from app.config import Config
import app.teleservices.bcp.utils as utils
import imaplib
from datetime import datetime
from sqlalchemy import text

def connect_to_email():
    try:
        mail = imaplib.IMAP4_SSL(Config.IMAP_HOST_TS, Config.IMAP_PORT_TS)
        mail.login(Config.IMAP_USER_TS, Config.IMAP_PASSWORD_TS)
        print("conexion exitosa")
        return mail
    except imaplib.IMAP4.error as e:
        print(f"Error al conectar: {e}")
        return None
    



def extract_data_bcp():
    try:
        mail = connect_to_email()
        conn = next(get_ts_session())      
        if not mail:
            print("Error: No se pudo conectar al servidor de correo.")
            return
        
        if not conn:
            print("Error: No se pudo conectar a la base de datos.")
            return

        mail.select(Config.CARPETA_ENTRADA_TS)

        email_ids = utils.search_recent_emails(mail)
        print(f"Correos leídos en el rango especificado: {len(email_ids)}")

        for email_id in email_ids:
            utils.process_mail(mail, email_id, conn)

        mail.expunge()
        
        with next(get_dts_session()) as session:
            utils.update_bot_last_run(session)                
        return True

    except Exception as e:
        print(f"Error procesando correos: {e}")
        return False
    finally:
        conn.close()
        mail.logout()
    
