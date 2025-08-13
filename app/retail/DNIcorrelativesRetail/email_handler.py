from datetime import datetime
import pytz
from app.config import Config
from app.common.mail import send_mail
from app.retail.common.s3_utils import get_attachment_from_s3

def send_results_email(s3_key, correlativos, total_registers):
    try:
        filename, content = get_attachment_from_s3(s3_key)
    except Exception as e:
        print(f"No se pudo leer el archivo desde S3: {e}")
        return
    current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d_%H%M')
    
    total_registros = len(correlativos) if correlativos is not None else 0
    total_registros_unicos = correlativos['case_number'].nunique() if correlativos is not None else 0
    
    subject = f'DNI Correlativos Retail {current_time}'
    recipients = Config.CORREO_DNICORRELATIVOSRETAIL.split(',')
    html_message = f"""
        <html><body>
        <p>Se envia la informacion de DNI correlativos para Retail de las ultimas 72 horas</p>
        <p>Total de registros: {total_registers}</p>
        <p>Total de DNI correlativos: {total_registros}</p>
        <p>Total de casos detectados: {total_registros_unicos}</p>
        </body></html>
    """
    
    send_mail(subject, html_message, recipients, [(filename, content)])

def send_empty_results_email(total_registers):
    """envia correo cuando no hay resultados"""
    current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d%H%M')
    subject = f'DNI Correlativos Retail {current_time}'
    recipients = Config.CORREO_DNICORRELATIVOSRETAIL.split(',')
    mensaje_html = f"""
        <html><body>
        <p>No se encontraron DNI correlativos para Retail en las ultimas 72 horas.</p>
        <p>Total de registros: {total_registers}</p>
        <p>Total de DNI correlativos: 0</p>
        <p>Total de casos detectados: 0</p>
        </body></html>
    """
    send_mail(subject, mensaje_html, recipients)