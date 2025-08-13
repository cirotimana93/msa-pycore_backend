import os
import pandas as pd
import traceback
from datetime import datetime

from app.common.mail import send_mail
from app.sources.dbCalimaco import dbCalimaco
from app.sources.dsGoogleSheet import dsGoogleSheet
from app.sources.dbTotalSecure import dbTotalSecure
from app.models.bot_executions import BotExecution
from app.models.cases import Case
from app.models.case_incident import CaseIncident 
from app.models.clients import Client
from app.config import Config

def get_LoginIpBlacklist():
    try:
        dfIpBlackList = dsGoogleSheet('10SqJRcqNZj4m8ROxrs8SqPbFgBgec-fCgiQqNxwTL9c').getData()
        ipsBlackList = []

        if(dfIpBlackList is None):
            raise Exception('Google Sheet no disponible o no se pudo conectar.')
        else:
            ipsBlackList = dfIpBlackList['IP'].tolist()

        #Se crea bot_executions
        bot_execution = BotExecution(
            bot_id=3,
            total_processed_records=0,
            total_detected_incidents=0
        )
        
        # Leer archivo donde se guarda la fecha y hora del ultimo login 
        output_dir = 'loginipblacklist/attachments'
        last_login_file = os.path.join(output_dir, f'lastLogin.txt')
        last_login = None

        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        elif os.path.exists(last_login_file):
            with open(last_login_file, 'r') as file:
                last_login = file.read().strip()
                os.remove(last_login_file)

        logins = dbCalimaco().getLastLogin(fecha_inicio=last_login)
        bot_execution.total_processed_records = len(logins)

        incident_data = []

        if (len(logins) > 0):
            # Guardar la fecha y hora del último login procesado
            last_login = logins[0][9]
            
        # Crear el archivo txt si no existe
        with open(last_login_file, 'w') as file:
            file.write(last_login.strftime('%Y-%m-%d %H:%M:%S'))

        for login in logins:
            if login[8] in ipsBlackList:
                incident_data.append({
                    "user": login[0],
                    "first_name": login[1],
                    "last_name": login[2],
                    "email": login[3],
                    "national_id_type": login[4],
                    "national_id": login[5],
                    "birthday": login[6],
                    "register_date": login[7],
                    "ip": login[8],
                    "login_date": login[9],
                    "regulatory_status": login[10]
                })

        bot_execution.total_detected_incidents = len(incident_data)

        #Se inserta el bot_execution
        dbTotalSecure().updateData(bot_execution.update_bot_last_execution())
        bot_execution.execution_id = dbTotalSecure().insertData(bot_execution.insert_query())

        if(len(incident_data) > 0):
            output_file = os.path.join(output_dir, f'LoginIpBlacklist.xlsx') 
            df = pd.DataFrame(incident_data)
            df.to_excel(output_file, index=False)
            
            if bot_execution.execution_id is not None:
                #Se inserta el case
                case = Case(
                    execution_id=bot_execution.execution_id,
                    description=f'Se detectaron {len(incident_data)} logins en una IP de la BLACKLIST',
                    state_id=1
                )
                case.case_id = dbTotalSecure().insertData(case.insert_query())

                if case.case_id is not None:
                    #Se inserta el case_incident
                    for incident in incident_data:
                        
                        client = Client(
                            first_name=incident['first_name'],
                            last_name=incident['last_name'],
                            email=incident['email'],
                            national_id_type=incident['national_id_type'],
                            national_id=incident['national_id'],
                            birthday=incident['birthday'],
                            calimaco_user=incident['user'],
                            calimaco_status=incident['regulatory_status']
                        )

                        client_id = dbTotalSecure().insertData(client.insert_query())

                        incident['register_date'] = incident['register_date'].isoformat()
                        incident['login_date'] = incident['login_date'].isoformat()

                        incident.pop('first_name', None)
                        incident.pop('last_name', None)
                        incident.pop('email', None)
                        incident.pop('national_id_type', None)
                        incident.pop('national_id', None)
                        incident.pop('birthday', None)
                        incident.pop('user', None)
                        incident.pop('regulatory_status', None)

                        case_incident = CaseIncident(
                            case_id=case.case_id,
                            data_json=incident,
                            client_id=client_id,
                            channel_id=1
                        )
                        dbTotalSecure().insertData(case_incident.insert_query())

                    mensaje_html = f'<html><body>'
                    mensaje_html += f'<p><h3>Se han detectado {len(incident_data)} logins en una IP de la BLACKLIST</h3></p>'
                    mensaje_html += f'<p><h5>Se ha registrado el caso N° {case.case_id} en el sistema TotalSecure</h5></p>'
                    mensaje_html += f'</body></html>'

                    send_mail('ALERTA: LOGIN en IP de BLACKLIST', mensaje_html, [Config.CORREO_PREVENCION_ONLINE], [output_file])
        return True
    except Exception:
        send_mail('ERROR ALERT ONLINE - LOGIN IP BLACKLIST', f'Error: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
        return False