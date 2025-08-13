import os
import traceback
from datetime import datetime

from rapidfuzz import fuzz
from app.common.mail import send_mail
from app.config import Config

from app.sources.dbDatabricks import dbDatabricks
from app.sources.dbTotalSecure import dbTotalSecure

from app.models.cases import Case
from app.models.case_incident import CaseIncident 
from app.models.bot_executions import BotExecution
from app.models.clients import Client

def get_ConcentracionIpRegistros():
    try:
        #Se crea bot_executions
        bot_execution = BotExecution(
            bot_id=15,
            total_processed_records=0,
            total_detected_incidents=0
        )

        hoy = datetime.now()
        output_dir = 'concentratorip/attachments'
        output_file = os.path.join(output_dir, f'TLS_Concentracion_IP_Registros.xlsx') 
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        result = dbDatabricks().getMvtClientIpConcentracion()

        bot_execution.total_processed_records = result.shape[0]
        #Se inserta el bot_execution
        dbTotalSecure().updateData(bot_execution.update_bot_last_execution())
        bot_execution.execution_id = dbTotalSecure().insertData(bot_execution.insert_query())

        if(result.shape[0] > 0):
            if bot_execution.execution_id is not None:
                #Se inserta el case
                case = Case(
                    execution_id=bot_execution.execution_id,
                    description=f'Se detectaron {result.shape[0]} usuarios registrados con concentracion de IP en registros TLS',
                    state_id=1
                )
                case.case_id = dbTotalSecure().insertData(case.insert_query())

                if case.case_id is not None:
                    
                    for index, row in result.iterrows():
                        data = row.to_dict()

                        client = Client(
                            first_name=data['first_name'],
                            last_name=data['last_name'],
                            email=data['email'],
                            national_id_type=data['national_id_type'],
                            national_id=data['national_id'],
                            birthday=str(data['birthday']),
                            mvt_id=data['user'],
                        )

                        client_id = dbTotalSecure().insertData(client.insert_query())

                        data.pop('user', None)
                        data.pop('first_name', None)
                        data.pop('last_name', None)
                        data.pop('email', None)
                        data.pop('national_id_type', None)
                        data.pop('national_id', None)
                        data.pop('birthday', None)
                        data.pop('user', None)

                        data['register_date'] = data['register_date'].isoformat()

                        case_incident = CaseIncident(
                            case_id=case.case_id,
                            data_json=data,
                            client_id=client_id,
                            channel_id=2
                        )

                        dbTotalSecure().insertData(case_incident.insert_query())
            
            result.to_excel(output_file, index=False)

            mensaje_html = f'<html><body>'
            mensaje_html += f'<p><h3>REPORTE CONCENTRACIÓN IP REGISTROS TLS {hoy.strftime("%d/%m/%Y")}</h3></p>'
            mensaje_html += f'</body></html>'

            send_mail(f'REPORTE CONCENTRACIÓN IP REGISTROS TLS - {hoy.strftime("%d/%m/%Y")}', 
                            mensaje_html,
                            [Config.CORREO_PREVENCION_TELESERVICIOS],
                            [output_file]
                        )
            return True
    except Exception:
        print(f"ERROR ALERT - CONCENTRACION IP REGISTROS TLS: {traceback.format_exc()}")
        send_mail('ERROR ALERT - CONCENTRACION IP REGISTROS TLS', traceback.format_exc(), ['mario.robles@apuestatotal.com'])
        return False