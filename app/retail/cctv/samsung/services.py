from app.common.database import get_cctv_session, get_dts_session
import app.retail.cctv.samsung.utils as utils 
from googleapiclient.errors import HttpError
from datetime import datetime
from sqlalchemy import text

service = utils.get_service()

def extract_data_samsung(service):
    today = utils.get_today()
    print(today)

    conn = next(get_cctv_session())
    if not conn:
        print("No se pudo establecer conexión con la base de datos.")
        return

    try:
        messages = utils.get_messages_in_date_range(service, today)
        if not messages:
            print("No se encontraron en los rangos indicados.")
            return

        for message in messages:
            utils.process_mail(service, message, conn, today)
            
        with next(get_dts_session()) as session:
            utils.update_bot_last_run(session)
            
        return True

    except HttpError as error:
        print(f"Se produjo un error al acceder a Gmail: {error}")
        return False
    finally:
        conn.close()
