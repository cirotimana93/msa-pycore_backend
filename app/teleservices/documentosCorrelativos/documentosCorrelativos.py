import os
import traceback
from datetime import datetime

from app.sources.dbDatabricks import dbDatabricks
from app.common.mail import send_mail
from app.config import Config

# Obtener el primer día del mes en curso
def get_DocumentosCorrelativos():
    try:
        hoy = datetime.now()
        output_dir = 'documentoscorrelativos/attachments'
        output_file = os.path.join(output_dir, f'TLS_Correlativos_Ultimas_72H.xlsx') 
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        result = dbDatabricks().getCorrelativosLast72H()
        result.to_excel(output_file, index=False)

        mensaje_html = f'<html><body>'
        mensaje_html += f'<p><h3>REPORTE CORRELATIVOS ULT 72H {hoy.strftime("%d/%m/%Y")}</h3></p>'
        mensaje_html += f'</body></html>'

        send_mail(f'REPORTE CORRELATIVOS ULT 72H - {hoy.strftime("%d/%m/%Y")}', 
                        mensaje_html,
                        [Config.CORREO_PREVENCION_TELESERVICIOS],
                        [output_file]
                    )
        return True
    except Exception:
        print(f"Error: {traceback.format_exc()}")
        send_mail('ERROR - REPORTE CORRELATIVOS TLS', traceback.format_exc(), ['mario.robles@apuestatotal.com'])
        return False