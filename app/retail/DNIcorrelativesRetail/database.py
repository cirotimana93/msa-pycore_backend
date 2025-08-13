from sqlalchemy import text
from datetime import datetime
import pytz
from app.common.database import get_dts_session
from app.retail.models.bot_executions import *
from app.retail.models.bots import *
from app.retail.models.cases import *
from app.retail.models.case_incident import *
from app.retail.DNIcorrelativesRetail.utils import *

exclude_cols = [
    "first_name", "last_name", "email",
    "national_id_type", "national_id", "birthday"
]

def save_to_database(correlativos, total_registers, total_registros):
    """guarda los resultados en la base de datos"""
    with next(get_dts_session()) as session:
        execution_id = insert_bot_execution(session, total_registers, total_registros)
        
        if correlativos is not None and len(correlativos) > 0:
            for case_number, group in correlativos.groupby('case_number'):
                case_id = insert_case(session, execution_id, len(group))
                insert_incidents(session, case_id, group)
        
        update_bot_last_run(session)
        session.commit()

def insert_bot_execution(session, total_processed, total_detected):
    """Insertar en Bot_Executions"""
    bot_execution = Bot_Executions(
        bot_id = 9,
        executed_at=datetime.now(pytz.timezone("America/Lima")),
        total_processed_records=int(total_processed),
        total_detected_incidents=int(total_detected)
    )
    session.add(bot_execution)
    session.commit()
    session.refresh(bot_execution)  # Para obtener el id generado
    return bot_execution.id

def insert_case(session, execution_id, incident_count):
    """Insertar en Case"""
    descripcion = (
        f"DNI correlativos en Retails de las ultimas 72 horas. "
        f"Total de incidencias: {incident_count}"
    )
    case = Cases(
        execution_id=execution_id,
        capture_date=datetime.now(pytz.timezone("America/Lima")),
        description=descripcion,
        state_id=1
    )
    session.add(case)
    session.commit()
    session.refresh(case)
    return case.id

def insert_incidents(session, case_id, group):
    """Insertar en Case_Incident"""


    upsert_cliente_stmt = text("""
        SELECT public.upsert_client(
            :first_name,
            :last_name,
            :email,
            :national_id_type,
            :national_id,
            :birthday,
            :calimaco_user,
            :mvt_id,
            :calimaco_status
        ) AS client_id
    """)

    for _, row in group.iterrows():
        result = session.execute(upsert_cliente_stmt, {
            "first_name": row["first_name"],
            "last_name": row["last_name"],
            "email": row["email"],
            "national_id_type": row["national_id_type"],
            "national_id": str(row["national_id"]),
            "birthday": row["birthday"],
            "calimaco_user": None,
            "mvt_id": None,
            "calimaco_status": None
        })
        client_id = result.scalar()
        safe_dict = convert_row_to_json_safe_dict_exclude(row, exclude_cols)
        incident = Case_Incident(
            case_id=case_id,
            data_json=safe_dict,
            client_id=client_id,
            channel_id=3
        )
        session.add(incident)
    session.commit()

def update_bot_last_run(session):
    """Actualiza Bots"""
    bot = session.query(Bots).filter(Bots.id == 9).first()
    if bot:
        bot.last_run = datetime.now(pytz.timezone("America/Lima"))
        session.commit()


