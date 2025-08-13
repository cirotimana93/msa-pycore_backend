import pandas as pd
import os
import traceback

from app.models.bot_executions import BotExecution
from app.models.cases import Case
from app.models.case_incident import CaseIncident 
from app.models.clients import Client
from app.sources.dsGoogleSheet import dsGoogleSheet
from app.sources.dbCalimaco import dbCalimaco
from app.sources.dbTotalSecure import dbTotalSecure
from app.common.mail import send_mail
from app.config import Config

def get_DepositosAnomalos():
    try:     
        #Se crea bot_executions
        bot_execution = BotExecution(
            bot_id=4,
            total_processed_records=0,
            total_detected_incidents=0
        )

        # Cargar los datos en un DataFrame
        df = dbCalimaco().getLastIncomes()
        dfVip = dsGoogleSheet('1oeu7rXWU2LdJP6lf9Wpb5fPIbHEa-eYWqAR_sYunzOI').getData()

        bot_execution.total_processed_records = df.shape[0]

        # Archivo con registros historicos
        output_dir = 'depositosanomalos/attachments'
        history_file = os.path.join(output_dir, f'online_depositos_anomalos_history.csv') 

        # Verificar si el archivo history_file existe
        if os.path.exists(history_file):
            history_df = pd.read_csv(history_file)
            if (history_df.shape[0] > 0): 
                history_df['updated_date'] = pd.to_datetime(history_df['updated_date'], format='%Y-%m-%d %H:%M:%S')
            else:
                history_df = None
        else:
            history_df = None

        if(df.shape[0] > 0):
            # Calcular la media y la desviación estándar
            mean_amount = df['amount'].mean()
            std_amount = df['amount'].std()

            # Calcular el z-score para cada transacción
            df['z_score'] = (df['amount'] - mean_amount) / std_amount

            # Calcular el porcentaje de desviación respecto al rango estándar
            df['percent_deviation'] = abs(df['z_score']) * 100

            # Agregar la columna "comments"
            df['comments'] = df['z_score'].apply(
                lambda z: "El monto está fuera del rango estándar (outlier)" if abs(z) > 3 else "El monto está dentro del rango estándar"
            )

            # Filtrar los valores fuera del rango z-score > 3 o < -3
            outliers = df[df['comments'] == "El monto está fuera del rango estándar (outlier)"]

            # Filtrar los usuarios VIP
            outliers = outliers[~outliers['user'].isin(dfVip['user'])]

            if(outliers.shape[0] > 0 and history_df is not None):
                # Crear llaves únicas para comparar los outliers con el historial
                columns_to_combine = ['user', 'amount', 'method', 'type', 'status', 'updated_date']
                outliers['unique'] = outliers[columns_to_combine].apply(lambda row: '_'.join(row.astype(str)), axis=1)
                history_df['unique'] = history_df[columns_to_combine].apply(lambda row: '_'.join(row.astype(str)), axis=1)

                # Filtrar los outliers que ya están en el historial
                outliers = outliers[~outliers['unique'].isin(history_df['unique'])]

                outliers = outliers.drop(columns=['unique'])
                history_df = history_df.drop(columns=['unique'])

                # Si hay outliers nuevos, agregar la fecha de actualización
                history_df = history_df[history_df['updated_date'] > df['updated_date'].min()]
                history_df = pd.concat([history_df, outliers], ignore_index=True)

            else:
                # Si no hay historial, guardar todos los outliers
                history_df = outliers.copy()
            
            history_df.to_csv(history_file, mode='w', header=True, index=False)

            bot_execution.total_detected_incidents = outliers.shape[0]
            dbTotalSecure().updateData(bot_execution.update_bot_last_execution())
            bot_execution.execution_id = dbTotalSecure().insertData(bot_execution.insert_query())

            if(outliers.shape[0] > 0):
                # Crear un resumen con los cálculos estadísticos
                stats_summary = {
                    'Metric': ['Mean', 'Standard Deviation', 'Min Range (-3σ)', 'Max Range (+3σ)'],
                    'Value': [
                        mean_amount,
                        std_amount,
                        mean_amount - 3 * std_amount,
                        mean_amount + 3 * std_amount
                    ]
                }
                stats_df = pd.DataFrame(stats_summary)

                # Guardar los datos en un archivo Excel con múltiples hojas
                output_file = os.path.join(output_dir, f'Transacciones_Sospechosas.xlsx') 

                with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
                    df.to_excel(writer, sheet_name="Data ultimas 24 horas", index=False)
                    stats_df.to_excel(writer, sheet_name="Stats Summary", index=False)
                    outliers.to_excel(writer, sheet_name="Transacciones_Sospechosas", index=False)

                case = Case(
                    execution_id=bot_execution.execution_id,
                    description=f'Se detectaron {outliers.shape[0]} transacciones sospechosas en las últimas 24 horas',
                    state_id=1
                )
                case.case_id = dbTotalSecure().insertData(case.insert_query())
                
                if case.case_id is not None:
                    # Se inserta el case_incident
                    for index, row in outliers.iterrows():
                        data = row.to_dict()

                        client = Client(
                            first_name=data['first_name'],
                            last_name=data['last_name'],
                            email=data['email'],
                            national_id_type=data['national_id_type'],
                            national_id=data['national_id'],
                            birthday=data['birthday'],
                            calimaco_user=data['user'],
                        )

                        client_id = dbTotalSecure().insertData(client.insert_query())

                        data['register_date'] = data['register_date'].isoformat()
                        data['updated_date'] = data['updated_date'].isoformat()

                        data.pop('Idplayer', None)
                        data.pop('Nombres y Apellidos', None)
                        data.pop('first_name', None)
                        data.pop('last_name', None)
                        data.pop('email', None)
                        data.pop('national_id_type', None)
                        data.pop('national_id', None)
                        data.pop('birthday', None)
                        data.pop('user', None)

                        case_incident = CaseIncident(
                            case_id=case.case_id,
                            data_json=data,
                            client_id=client_id,
                            channel_id=1
                        )
                        dbTotalSecure().insertData(case_incident.insert_query())

                mensaje_html = f'<html><body>'
                mensaje_html += f'<p><h3>SE HAN IDENTIFICADO DEPÓSITOS ANOMALOS EN LAS ÚLTIMAS 24H VER ADJUNTO</h3></p>'
                mensaje_html += f'<p><h4>Se ha registrado el caso N° {case.case_id} en el sistema TotalSecure</h4></p>'
                mensaje_html += f'</body></html>'

                send_mail('ALERTA: DEPOSITOS ANOMALOS', 
                            mensaje_html,
                            [Config.CORREO_PREVENCION_ONLINE],
                            [output_file]
                            )
        return True
    except Exception:
        send_mail('ERROR ALERT ONLINE - DEPOSITOS ANOMALOS', f'Error: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
        return False