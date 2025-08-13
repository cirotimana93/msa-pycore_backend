import os
import pandas as pd
import traceback
from rapidfuzz import fuzz
from app.common.mail import send_mail
from app.config import Config

from app.sources.dbCalimaco import dbCalimaco
from app.sources.dbTotalSecure import dbTotalSecure

from app.models.cases import Case
from app.models.case_incident import CaseIncident 
from app.models.bot_executions import BotExecution
from app.models.clients import Client

def get_SimilitudEmail():
    try:
        df = dbCalimaco().getUsuariosMail()

        #Se crea bot_executions
        bot_execution = BotExecution(
            bot_id=10,
            total_processed_records=0,
            total_detected_incidents=0
        )
        bot_execution.total_processed_records = df.shape[0]

        # ===================== PROCESO DE SIMILITUD ENTRE EMAILS =====================
        emails_info = df.drop_duplicates(subset='email').set_index('email')

        results = []
        emails = emails_info.index.tolist()

        for i, email1 in enumerate(emails):
            for email2 in emails[i+1:]:
                score = fuzz.ratio(email1, email2)
                if score >= 90:
                    user1 = emails_info.loc[email1]
                    user2 = emails_info.loc[email2]
                    results.append({
                        'user_1': user1['user'],
                        'first_name_1' : user1['first_name'],
                        'last_name_1': user1['last_name'],
                        'full_name_1': user1['full_name'],
                        'email_1': email1,
                        'register_date_1': user1['register_date'],
                        'national_id_type_1': user1['national_id_type'],
                        'national_id_1': user1['national_id'],
                        'birthday_1': user1['birthday'],
                        'realizo_deposito_1': user1['realizo_deposito'],
                        'regulatory_status_1': user1['regulatory_status'],

                        'user_2': user2['user'],
                        'first_name_2' : user2['first_name'],
                        'last_name_2': user2['last_name'],
                        'full_name_2': user2['full_name'],
                        'email_2': email2,
                        'register_date_2': user2['register_date'],
                        'national_id_type_2': user2['national_id_type'],
                        'national_id_2': user2['national_id'],
                        'birthday_2': user2['birthday'],
                        'realizo_deposito_2': user2['realizo_deposito'],
                        'regulatory_status_2': user2['regulatory_status'],

                        'similarity_pct': round(score, 2)
                    })

        bot_execution.total_detected_incidents = len(results)
        #Se inserta el bot_execution
        dbTotalSecure().updateData(bot_execution.update_bot_last_execution())
        bot_execution.execution_id = dbTotalSecure().insertData(bot_execution.insert_query())

        # ===================== EXPORTAR RESULTADO =====================
        if(len(results) > 0):
            if bot_execution.execution_id is not None:
                #Se inserta el case
                case = Case(
                    execution_id=bot_execution.execution_id,
                    description=f'Se detectaron {len(results)} emails similares',
                    state_id=1
                )
                case.case_id = dbTotalSecure().insertData(case.insert_query())

                if case.case_id is not None:
                    df_result = pd.DataFrame(results)

                    #Se inserta el case_incident
                    tempId = 0
                    for incident in results:
                        
                        client1 = Client(
                            first_name=incident['first_name_1'],
                            last_name=incident['last_name_1'],
                            email=incident['email_1'],
                            national_id_type=incident['national_id_type_1'],
                            national_id=incident['national_id_1'],
                            birthday=incident['birthday_1'],
                            calimaco_user=incident['user_1'],
                            calimaco_status=incident['regulatory_status_1']
                        )

                        client2 = Client(
                            first_name=incident['first_name_2'],
                            last_name=incident['last_name_2'],
                            email=incident['email_2'],
                            national_id_type=incident['national_id_type_2'],
                            national_id=incident['national_id_2'],
                            birthday=incident['birthday_2'],
                            calimaco_user=incident['user_2'],
                            calimaco_status=incident['regulatory_status_2']
                        )

                        client_id_1 = dbTotalSecure().insertData(client1.insert_query())
                        client_id_2 = dbTotalSecure().insertData(client2.insert_query())

                        incident['user_1'] = str(incident['user_1'])
                        incident['user_2'] = str(incident['user_2'])
                        incident['register_date_1'] = incident['register_date_1'].isoformat()
                        incident['register_date_2'] = incident['register_date_2'].isoformat()

                        # Remove unnecessary fields from the incident dictionary
                        incident.pop('first_name_1', None)
                        incident.pop('last_name_1', None)
                        incident.pop('full_name_1', None)
                        incident.pop('email_1', None)
                        incident.pop('national_id_type_1', None)
                        incident.pop('national_id_1', None)
                        incident.pop('birthday_1', None)
                        incident.pop('regulatory_status_1', None)

                        incident.pop('first_name_2', None)
                        incident.pop('last_name_2', None)
                        incident.pop('full_name_2', None)
                        incident.pop('email_2', None)
                        incident.pop('national_id_type_2', None)
                        incident.pop('national_id_2', None)
                        incident.pop('birthday_2', None)
                        incident.pop('regulatory_status_2', None)

                        if( tempId != client1.calimaco_user):
                            case_incident = CaseIncident(
                                case_id=case.case_id,
                                data_json=incident,
                                client_id=client_id_1,
                                channel_id=1
                            )
                            dbTotalSecure().insertData(case_incident.insert_query()) 

                        case_incident = CaseIncident(
                            case_id=case.case_id,
                            data_json=incident,
                            client_id=client_id_2,
                            channel_id=1
                        )
                        dbTotalSecure().insertData(case_incident.insert_query())

                        tempId = client1.calimaco_user

                    output_dir = 'emailsimilares/attachments'
                    output_file = os.path.join(output_dir, f'Resultado_Emails_Similares_Online.xlsx') 
                    if not os.path.exists(output_dir):
                        os.makedirs(output_dir)
                    df_result.to_excel(output_file, index=False)

                    mensaje_html = f'<html><body>'
                    mensaje_html += f'<p><h3>SE HAN IDENTIFICADO USUARIOS CON EMAIL SIMILARES</h3></p>'
                    mensaje_html += f'<p><h4>Se ha registrado el caso N° {case.case_id} en el sistema TotalSecure</h4></p>'
                    mensaje_html += f'</body></html>'

                    send_mail('ALERTA: EMAILS SIMILARES DETECTADOS', 
                                        mensaje_html,
                                        [Config.CORREO_PREVENCION_ONLINE],
                                        [output_file]
                                        )
        return True
    except Exception as e:
        send_mail('ERROR ALERT ONLINE - SIMILITUD EMAIL', f'Error: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
        return False
