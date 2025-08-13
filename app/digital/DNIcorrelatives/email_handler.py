from datetime import datetime
import pytz
import os
from app.config import Config
from app.common.mail import send_mail

def send_email_with_results(df, total_dni, output_dir):
    """envia un correo con los resultados del analisis"""
    current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d_%H%M') + '00'
    
    # generar archivo csv
    csv_file_path = os.path.join(output_dir, f'DNICorrelativos_{current_time}.csv')
    df.to_csv(csv_file_path, index=False)
    
    # preparar datos para el correo
    total_registros = len(df)
    total_registros_unicos = df['case_number'].nunique()
    
    # construir mensaje
    subject = f'DNI Correlativos {current_time}'
    recipients = Config.CORREO_DNICORRELATIVOS.split(',')
    mensaje_html = f"""
        <html><body>
        <p>Se envia la informacion de DNI correlativos de las ultimas 48 horas</p>
        <p>Total de registros: {total_dni}</p>
        <p>Total de DNI correlativos: {total_registros}</p>
        <p>Total de casos detectados: {total_registros_unicos}</p>
        </body></html>
    """
    
    # enviar correo
    send_mail(subject, mensaje_html, recipients, [csv_file_path])

def send_empty_results_email(total_dni):
    """envia un correo cuando no hay resultados"""
    current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d_%H%M') + '00'
    subject = f'DNI Correlativos {current_time}'
    recipients = Config.CORREO_DNICORRELATIVOS.split(',')
    mensaje_html = f"""
        <html><body>
        <p>No se encontraron DNI correlativos en las ultimas 48 horas.</p>
        <p>Total de registros: {total_dni}</p>
        <p>Total de DNI correlativos: 0</p>
        <p>Total de casos detectados: 0</p>
        </body></html>
    """
    send_mail(subject, mensaje_html, recipients)