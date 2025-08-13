from datetime import datetime, timedelta
import pytz
import os
from app.config import Config
from app.common.mail import send_mail
from app.digital.kushki.s3_utils import get_attachment_from_s3

def send_email_with_results(s3_key, metricas, period):
    try:
        filename, content = get_attachment_from_s3(s3_key)
    except Exception as e:
        print(f"No se pudo leer el archivo desde S3: {e}")
        return
    
    hora_actual = datetime.now(pytz.timezone("America/Lima")).strftime('%H:%M:%S')

    ##current_time = (datetime.now(pytz.timezone("America/Lima")) - timedelta(days=1)).strftime('%Y-%m-%d')
    subject = f'Conciliacion Kushki  {period}'
    recipients = Config.CORREO_KUSHKI.split(',')
    mensaje_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta http-equiv="Content-Type" content="text/html; charset=utf-8">
    </head>
    <body style="font-family: Arial, sans-serif; margin: 0; padding: 0; color: #333;">
        <!-- Encabezado -->
        <table width="100%" cellpadding="0" cellspacing="0" bgcolor="#0056b3">
            <tr>
                <td align="center" style="padding: 15px;">
                    <h1 style="color: white; margin: 0;">Reporte de Conciliación Kushki vs Calimaco</h1>
                    <p style="color: white; margin: 5px 0 0;">Resumen de operaciones - Fecha {period}</p>
                </td>
            </tr>
        </table>
        
        <!-- Contenido principal -->
        <table width="100%" cellpadding="20" cellspacing="0" style="border: 1px solid #ddd; border-top: none;">
            <tr>
                <td>
                    <!-- Sección Datos Analizados -->
                    <table width="100%" cellpadding="15" cellspacing="0" bgcolor="#f9f9f9" style="margin-bottom: 15px; border-radius: 5px;">
                        <tr>
                            <td>
                                <h2 style="color: #0056b3; margin-top: 0; border-bottom: 2px solid #f0f0f0; padding-bottom: 10px;">📊 Datos Analizados</h2>
                                <p><strong style="color: #2c3e50;">Total registros Calimaco:</strong> <span style="color: #0056b3; font-weight: bold;">{metricas['total_calimaco']}</span></p>
                                <p><strong style="color: #2c3e50;">Total registros Kushki:</strong> <span style="color: #0056b3; font-weight: bold;">{metricas['total_kushki']}</span></p>
                            </td>
                        </tr>
                    </table>
                    
                    <!-- Sección Registros Aprobados -->
                    <table width="100%" cellpadding="15" cellspacing="0" bgcolor="#f9f9f9" style="margin-bottom: 15px; border-radius: 5px;">
                        <tr>
                            <td>
                                <h2 style="color: #0056b3; margin-top: 0; border-bottom: 2px solid #f0f0f0; padding-bottom: 10px;">✅ Registros Aprobados</h2>
                                <p><strong style="color: #2c3e50;">Calimaco:</strong> <span style="color: #0056b3; font-weight: bold;">{metricas['aprobados_calimaco']}</span></p>
                                <p><strong style="color: #2c3e50;">Kushki:</strong> <span style="color: #0056b3; font-weight: bold;">{metricas['aprobados_kushki']}</span></p>
                            </td>
                        </tr>
                    </table>
                    
                    <!-- Sección Recaudación (destacada) -->
                    <table width="100%" cellpadding="15" cellspacing="0" bgcolor="#e8f4fd" style="margin-bottom: 15px; border-left: 4px solid #0056b3;">
                        <tr>
                            <td>
                                <h2 style="color: #0056b3; margin-top: 0;">💰 Recaudación Total</h2>
                                <p><strong style="color: #2c3e50;">Calimaco:</strong> <span style="color: #0056b3; font-weight: bold;">S/. {metricas['recaudacion_calimaco']}</span></p>
                                <p><strong style="color: #2c3e50;">Kushki:</strong> <span style="color: #0056b3; font-weight: bold;">S/. {metricas['recaudacion_kushki']}</span></p>
                            </td>
                        </tr>
                    </table>
                    
                    <!-- Sección Conciliación Final -->
                    <table width="100%" cellpadding="15" cellspacing="0" bgcolor="#f9f9f9" style="margin-bottom: 15px; border-radius: 5px;">
                        <tr>
                            <td>
                                <h2 style="color: #0056b3; margin-top: 0; border-bottom: 2px solid #f0f0f0; padding-bottom: 10px;">🔍 Conciliación Final</h2>
                                <p><strong style="color: #2c3e50;">Registros conciliados:</strong> <span style="color: #0056b3; font-weight: bold;">{metricas['conciliados_total']}</span></p>
                                <p><strong style="color: #2c3e50;">Monto Calimaco:</strong> <span style="color: #0056b3; font-weight: bold;">S/. {metricas['conciliados_monto_calimaco']}</span></p>
                                <p><strong style="color: #2c3e50;">Monto Kushki:</strong> <span style="color: #0056b3; font-weight: bold;">S/. {metricas['conciliados_monto_kushki']}</span></p>
                            </td>
                        </tr>
                    </table>
                    
                    <!-- Pie de página -->
                    <table width="100%" cellpadding="0" cellspacing="0">
                        <tr>
                            <td align="center" style="padding-top: 30px; color: #777; font-size: 0.9em;">
                                <p>Este reporte fue generado automáticamente - {hora_actual}</p>
                                <p>⚠️ En caso de discrepancias, revisar el sistema recaudador.</p>
                                <p style="margin: 10px 0 0; font-size: 12px; color: #666;">Prevención de Fraude<br>© 2025</p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """


    # enviar correo con adjunto en memoria
    send_mail(subject, mensaje_html, recipients, [(filename, content)])


def send_email_with_results_month(s3_key, metricas, period):
    try:
        filename, content = get_attachment_from_s3(s3_key)
    except Exception as e:
        print(f"No se pudo leer el archivo desde S3: {e}")
        return
    
    hora_actual = datetime.now(pytz.timezone("America/Lima")).strftime('%H:%M:%S')
    subject = f'Conciliacion Kushki para el periodo {period}'
    recipients = Config.CORREO_KUSHKI.split(',')
    mensaje_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta http-equiv="Content-Type" content="text/html; charset=utf-8">
    </head>
    <body style="font-family: Arial, sans-serif; margin: 0; padding: 0; color: #333;">
        <!-- Encabezado -->
        <table width="100%" cellpadding="0" cellspacing="0" bgcolor="#0056b3">
            <tr>
                <td align="center" style="padding: 15px;">
                    <h1 style="color: white; margin: 0;">Reporte de Conciliación Kushki vs Calimaco</h1>
                    <p style="color: white; margin: 5px 0 0;">Resumen de operaciones - Periodo {period}</p>
                </td>
            </tr>
        </table>
        
        <!-- Contenido principal -->
        <table width="100%" cellpadding="20" cellspacing="0" style="border: 1px solid #ddd; border-top: none;">
            <tr>
                <td>
                    <!-- Sección Datos Analizados -->
                    <table width="100%" cellpadding="15" cellspacing="0" bgcolor="#f9f9f9" style="margin-bottom: 15px; border-radius: 5px;">
                        <tr>
                            <td>
                                <h2 style="color: #0056b3; margin-top: 0; border-bottom: 2px solid #f0f0f0; padding-bottom: 10px;">📊 Datos Analizados</h2>
                                <p><strong style="color: #2c3e50;">Total registros Calimaco:</strong> <span style="color: #0056b3; font-weight: bold;">{metricas['total_calimaco']}</span></p>
                                <p><strong style="color: #2c3e50;">Total registros Kushki:</strong> <span style="color: #0056b3; font-weight: bold;">{metricas['total_kushki']}</span></p>
                            </td>
                        </tr>
                    </table>
                    
                    <!-- Sección Registros Aprobados -->
                    <table width="100%" cellpadding="15" cellspacing="0" bgcolor="#f9f9f9" style="margin-bottom: 15px; border-radius: 5px;">
                        <tr>
                            <td>
                                <h2 style="color: #0056b3; margin-top: 0; border-bottom: 2px solid #f0f0f0; padding-bottom: 10px;">✅ Registros Aprobados</h2>
                                <p><strong style="color: #2c3e50;">Calimaco:</strong> <span style="color: #0056b3; font-weight: bold;">{metricas['aprobados_calimaco']}</span></p>
                                <p><strong style="color: #2c3e50;">Kushki:</strong> <span style="color: #0056b3; font-weight: bold;">{metricas['aprobados_kushki']}</span></p>
                            </td>
                        </tr>
                    </table>
                    
                    <!-- Sección Recaudación (destacada) -->
                    <table width="100%" cellpadding="15" cellspacing="0" bgcolor="#e8f4fd" style="margin-bottom: 15px; border-left: 4px solid #0056b3;">
                        <tr>
                            <td>
                                <h2 style="color: #0056b3; margin-top: 0;">💰 Recaudación Total</h2>
                                <p><strong style="color: #2c3e50;">Calimaco:</strong> <span style="color: #0056b3; font-weight: bold;">S/. {metricas['recaudacion_calimaco']}</span></p>
                                <p><strong style="color: #2c3e50;">Kushki:</strong> <span style="color: #0056b3; font-weight: bold;">S/. {metricas['recaudacion_kushki']}</span></p>
                            </td>
                        </tr>
                    </table>
                    
                    <!-- Sección Conciliación Final -->
                    <table width="100%" cellpadding="15" cellspacing="0" bgcolor="#f9f9f9" style="margin-bottom: 15px; border-radius: 5px;">
                        <tr>
                            <td>
                                <h2 style="color: #0056b3; margin-top: 0; border-bottom: 2px solid #f0f0f0; padding-bottom: 10px;">🔍 Conciliación Final</h2>
                                <p><strong style="color: #2c3e50;">Registros conciliados:</strong> <span style="color: #0056b3; font-weight: bold;">{metricas['conciliados_total']}</span></p>
                                <p><strong style="color: #2c3e50;">Monto Calimaco:</strong> <span style="color: #0056b3; font-weight: bold;">S/. {metricas['conciliados_monto_calimaco']}</span></p>
                                <p><strong style="color: #2c3e50;">Monto Kushki:</strong> <span style="color: #0056b3; font-weight: bold;">S/. {metricas['conciliados_monto_kushki']}</span></p>
                            </td>
                        </tr>
                    </table>
                    
                    <!-- Pie de página -->
                    <table width="100%" cellpadding="0" cellspacing="0">
                        <tr>
                            <td align="center" style="padding-top: 30px; color: #777; font-size: 0.9em;">
                                <p>Este reporte fue generado automáticamente - {hora_actual}</p>
                                <p>⚠️ En caso de discrepancias, revisar el sistema recaudador.</p>
                                <p style="margin: 10px 0 0; font-size: 12px; color: #666;">Prevención de Fraude<br>© 2025</p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """

    # enviar correo con adjunto en memoria
    send_mail(subject, mensaje_html, recipients, [(filename, content)])