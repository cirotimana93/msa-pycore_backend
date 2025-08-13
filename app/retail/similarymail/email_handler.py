from datetime import datetime
import pytz
from app.config import Config
from app.common.mail import send_mail
from app.retail.common.s3_utils import get_attachment_from_s3

def send_results_email(s3_key, df_similarymail, total_registers):
    try:
        filename, content = get_attachment_from_s3(s3_key)
    except Exception as e:
        print(f"No se pudo leer el archivo desde S3: {e}")
        return
    current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d_%H%M')
    
    total_registros = len(df_similarymail) if df_similarymail is not None else 0
    total_registros_unicos = df_similarymail['case_number'].nunique() if df_similarymail is not None else 0
    
    subject = f'Correos Similares Retail {current_time}'
    recipients = Config.CORREO_SIMILITUEMAILRETAIL.split(',')
    html_message = f"""
        <html><body>
        <p>Se envia la informacion de Correos con similitud superior al 90% para Retail de las ultimas 72 horas.</p>
        <p>Total de registros: {total_registers}</p>
        <p>Total de correos con similitud: {total_registros}</p>
        <p>Total de casos detectados: {total_registros_unicos}</p>
        </body></html>
    """

    send_mail(subject, html_message, recipients, [(filename, content)])

def send_empty_results_email(total_registers):
    """envia correo cuando no hay resultados"""
    current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d%H%M')
    subject = f'Correos Similares Retail {current_time}'
    recipients = Config.CORREO_SIMILITUEMAILRETAIL.split(',')
    mensaje_html = f"""
        <html><body>
        <p>No se encontraron Correos con similitud superior al 90% para Retail de las ultimas 72 horas.</p>
        <p>Total de registros: {total_registers}</p>
        <p>Total de correos con similitud: 0</p>
        <p>Total de casos detectados: 0</p>
        </body></html>
    """
    send_mail(subject, mensaje_html, recipients)