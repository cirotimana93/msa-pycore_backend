import os
import traceback
import pandas as pd

from app.common.mail import send_mail
from app.config import Config

from app.sources.dbDatabricks import dbDatabricks

def get_DepositosRetirosTlsRetail():
    try:
        df = dbDatabricks().getDepositosRetirosRetailTlsRetai()
        if df is None or df.empty:
            return True
        
        # Archivo con registros historicos
        output_dir = 'depositosretirostlsretail/attachments'
        history_file = os.path.join(output_dir, f'depositos_retitos_tls_retail_history.csv') 

        # Verificar si el archivo history_file existe
        if os.path.exists(history_file):
            history_df = pd.read_csv(history_file)
            if (history_df.shape[0] > 0): 
                history_df['registro'] = pd.to_datetime(history_df['registro'], format='%Y-%m-%d %H:%M:%S')
            else:
                history_df = None
        else:
            history_df = None

        if df.shape[0] > 0:
            # Filtrar los registros que no están en el historial
            if history_df is not None:
                new_records = df[~df['id'].isin(history_df['id'])]
            else:
                new_records = df

            if new_records.shape[0] > 0:
                # Guardar los nuevos registros en el archivo de historial
                if history_df is not None:
                    history_df = history_df[history_df['registro'] > df['registro'].min()]
                    history_df = pd.concat([history_df, new_records], ignore_index=True)
                else:
                    history_df = new_records

                # Guardar el DataFrame actualizado en el archivo CSV
                os.makedirs(output_dir, exist_ok=True)
                history_df.to_csv(history_file, index=False)

                output_file = os.path.join(output_dir, f'DepositosRetirosSospechosTLSRetail.xlsx')
                with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
                    new_records.to_excel(writer, sheet_name="Depositos Retiros Sospechos TLS Retail", index=False)


                mensaje_html = f'<html><body>'
                mensaje_html += f'<p><h3>SE HAN IDENTIFICADO DEPÓSITOS/RETIROS ANOMALOS DE TLS EN RETAIL EN LAS ÚLTIMAS 24H VER ADJUNTO</h3></p>'

                # Agregar tabla de datos
                mensaje_html += f'<table border="1" style="border-collapse: collapse;">'
                mensaje_html += f'<tr>'
                for column in new_records.columns:
                    mensaje_html += f'<th>{column}</th>'
                mensaje_html += f'</tr>'
                for index, row in new_records.iterrows():
                    mensaje_html += f'<tr>'
                    # Print the name of the column and its value
                    for column in new_records.columns:
                        mensaje_html += f'<td>{row[column]}</td>'
                    mensaje_html += f'</tr>'      
                mensaje_html += f'</table>'

                mensaje_html += f'<p>Para más detalles, consulte el archivo adjunto.</p>'
                mensaje_html += f'</body></html>'

                send_mail('ALERTA: DEPÓSITOS/RETIROS ANOMALOS DE TLS EN RETAIL', 
                            mensaje_html,
                            [Config.CORREO_PREVENCION_ONLINE],
                            [output_file]
                            ) 
        return True
    except Exception:
        print(f"ERROR ALERT - DEPOSITOS/RETIROS TLS/RETAIL: {traceback.format_exc()}")
        send_mail('ERROR ALERT - DEPOSITOS/RETIROS TLS/RETAIL', traceback.format_exc(), ['mario.robles@apuestatotal.com'])
        return False