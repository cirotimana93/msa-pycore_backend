import os
import pandas as pd
import email
import imaplib
import traceback

from app.models.retail_stores import RetailStores
from app.models.retail_cash_flow_reports import RetailCashFlowReport

from app.sources.dbTotalSecure import dbTotalSecure

from email.header import decode_header
from datetime import datetime, timedelta
from app.common.mail import send_mail

def get_FlujoCaja():
    try:
        # Configura tus datos
        EMAIL = "mario.robles@apuestatotal.com"
        APP_PASSWORD = "pcnp lrwk yguq jytq"
        IMAP_SERVER = "imap.gmail.com"
        IMAP_PORT = 993
        OUTPUT_FOLDER = "./data/flujocaja/attachments"
        FILE_PATH = None
        DF = None

        # Fechas de búsqueda
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        today = datetime.now().strftime("%Y-%m-%d")
        asunto_buscado = f"REPORTE - FLUJO DE EFECTIVO desde {yesterday} hasta {today}"
        archivo_buscado = f"reporte_FLUJO_DE_EFECTIVO_de_{yesterday}_al_{today}"
        
        # Conexión al servidor de CORREOS
        mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
        mail.login(EMAIL, APP_PASSWORD)
        mail.select("inbox")

        # Buscar correos con ese asunto
        status, messages = mail.search(None, f'SUBJECT "{asunto_buscado}"')

        if status == "OK":
            for num in messages[0].split():
                # Obtener el correo
                status, msg_data = mail.fetch(num, "(RFC822)")
                if status != "OK":
                    print("No se pudo obtener el mensaje.")
                    continue

                # Parsear el mensaje
                msg = email.message_from_bytes(msg_data[0][1])
                subject, encoding = decode_header(msg["Subject"])[0]
                if isinstance(subject, bytes):
                    subject = subject.decode(encoding or "utf-8")

                # Verificar si el mensaje tiene adjuntos
                for part in msg.walk():
                    if part.get_content_maintype() == "multipart":
                        continue
                    if part.get("Content-Disposition") is None:
                        continue
                    
                    filename = part.get_filename()
                    if filename:
                        filename_decoded = decode_header(filename)[0][0]
                        if isinstance(filename_decoded, bytes):
                            filename_decoded = filename_decoded.decode("utf-8")

                        if filename_decoded.startswith(archivo_buscado) and filename_decoded.endswith(".csv"):
                            # Guardar el archivo
                            if not os.path.isdir(OUTPUT_FOLDER):
                                os.makedirs(OUTPUT_FOLDER)

                            FILE_PATH = os.path.join(OUTPUT_FOLDER, filename_decoded)
                            with open(FILE_PATH, "wb") as f:
                                f.write(part.get_payload(decode=True))

                            # Leer el archivo y almacenarlo en la base de datos
                            DF = pd.read_csv(FILE_PATH, parse_dates=['Fecha'], dayfirst=True)

                            break  # Salir del bucle una vez que se encuentra el archivo

        mail.logout()

        if DF is None or DF.empty:
            print("No se encontró el archivo CSV esperado.")
            return False
        
        # Procesar cada fila del DataFrame
        for index, row in DF.iterrows():
            data = row.to_dict()

            retail_store = RetailStores(
                id = None,
                ceco = data['Ceco'],
                store_name = data['Nombre de Tienda'],
                commercial_zone = data['Zona Comercial']
            )

            retail_store.id = dbTotalSecure().insertData(retail_store.insert_query())
            
            if retail_store.id is None:
                print(f"Error al insertar la tienda: {retail_store.store_name}")
                continue
            
            # Convertir la fecha a date
            data['Fecha'] = pd.to_datetime(data['Fecha']).date()
            
            # Convertir texto a float para los campos numéricos
            data['Retiros Web Pendiente Pago'] = float(data['Retiros Web Pendiente Pago'].replace(',', ''))

            retail_cash_flow_report = RetailCashFlowReport(
                id = None,
                store_id = retail_store.id,
                report_date = data['Fecha'],
                supervisor = data['Supervisor'],
                cash_closing = data['Cierre Efectivo'],
                petty_cash = data['Fondo Fijo'],
                minimum_deposit = data['Depósito Mínimo'],
                pending_web_withdrawal = data['Retiros Web Pendiente Pago'],
                pending_payment = data['Pendiente de pago'],
                pending_payment_aterax = data['Pendiente de pago Aterax'],
                balance = data['Saldo'],
                store_action = data['Accion']
            )

            retail_cash_flow_report.id = dbTotalSecure().insertData(retail_cash_flow_report.insert_query())
        
        # Eliminar el archivo después de procesarlo
        os.remove(FILE_PATH)

        return True
    except Exception:
        print(f"ERROR ALERT - DEPOSITOS/RETIROS TLS/RETAIL: {traceback.format_exc()}")
        send_mail('ERROR ALERT - DEPOSITOS/RETIROS TLS/RETAIL', traceback.format_exc(), ['mario.robles@apuestatotal.com'])
        return False

if __name__ == "__main__":
    get_FlujoCaja()