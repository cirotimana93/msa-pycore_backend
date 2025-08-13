from datetime import datetime
import pytz
import os
from app.config import Config
from app.common.mail import send_mail

def send_email_with_results(df, total_ip, output_dir):
    """Envia un correo con los resultados del analisis"""
    current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d_%H%M') + '00'
    
    # generar archivo CSV
    csv_file_path = os.path.join(output_dir, f'ConcentradorIP_Registros_{current_time}.csv')
    df.to_csv(csv_file_path, index=False)
    
    # preparar datos para el correo
    total_registros = len(df)
    total_ips_unicas = df['ip'].nunique()
    df_ips_registros = df.groupby('ip').size().reset_index(name='registros').sort_values(by='registros', ascending=False)
    html_table = df_ips_registros.to_html(index=False).replace('&lt;', '<').replace('&gt;', '>')
    
    # construir mensaje
    subject = f'Concentracion IP - Registros {current_time}'
    recipients = Config.CORREO_CONCENTRACIONIP.split(',')
    mensaje_html = f"""
        <html><body>
        <p>Se envia la informacion de Concentracion de IP de los Registros de Digital de los ultimos 3 dias que tengan mas de 5 registros por IP.</p>
        <p>Total de registros: {total_ip}</p>
        <p>Total de concentraciones por IP: {total_registros}</p>
        <p>Total de casos detectados: {total_ips_unicas}</p>
        <p>Cantidad de registros por IP:</p>
        {html_table}
        </body></html>
    """
    
    # enviar correo
    send_mail(subject, mensaje_html, recipients, [csv_file_path])

def send_empty_results_email(total_ip):
    """Envia un correo cuando no hay resultados"""
    current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d_%H%M') + '00'
    subject = f'Concentracion IP - Registros {current_time}'
    recipients = Config.CORREO_CONCENTRACIONIP.split(',')
    mensaje_html = f"""
        <html><body>
        <p>No se encontraron concentraciones de IP en los ultimos 3 dias con mas de 5 registros por IP.</p>
        <p>Total de registros: {total_ip}</p>
        <p>Total de IPs unicas: 0</p>
        <p>Total de casos detectados: 0</p>
        </body></html>
    """
    send_mail(subject, mensaje_html, recipients)