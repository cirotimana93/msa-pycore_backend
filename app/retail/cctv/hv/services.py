from app.common.database import get_cctv_session, get_dts_session
import imaplib
from app.config import Config
import app.retail.cctv.hv.utils as utils
from datetime import datetime
from sqlalchemy import text

def connect_to_email():
    try:
        mail = imaplib.IMAP4_SSL(Config.IMAP_HOST_CCTV, Config.IMAP_PORT_CCTV)
        mail.login(Config.IMAP_USER_CCTV, Config.IMAP_PASSWORD_CCTV)
        print("conexion exitosa")
        return mail
    except imaplib.IMAP4.error as e:
        print(f"Error al conectar: {e}")
        return None
    


def extract_data_hv():
    mail = connect_to_email()
    conn = next(get_cctv_session())
    if not mail or not conn:
        return

    try:
        mail.select(Config.CARPETA_ENTRADA)
        email = utils.get_emails_in_range(mail)
        print(f"Correos encontrados: {len(email)}")

        for num in email:
            try:
                msg = utils.get_message(mail, num)
                if not msg:
                    continue

                data = utils.process_mail(msg)

                if data and len(data.get("name", "")) == 4:
                    utils.insert_event(conn, data, msg)
                    utils.move_mail_to_processed(mail, num)
                else:
                    print(f"Evento omitido: longitud del nombre inválida ({len(data.get('name', ''))})")

            except Exception as e:
                print(f" Error al procesar el correo {num}: {e}")

        mail.expunge()
        print(f"Correos procesados: {len(email)}")
        
        with next(get_dts_session()) as session:
            utils.update_bot_last_run(session)
            
        return True

    except Exception as e:
        print(f"Error general al procesar correos: {e}")
        return False

    finally:
        conn.close()
        mail.logout()


if __name__ == "__main__":
    extract_data_hv()