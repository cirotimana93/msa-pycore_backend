from app.digital.models.collectors import *
from app.digital.models.conciliation_files import *
from app.digital.models.conciliations import *


from datetime import datetime
import pytz

def insert_conciliations(session, conciliations_types, periods, amounts, amount_collectors):
    difference_amounts = abs(amounts - amount_collectors)
    conciliations_state = True if difference_amounts == 0 else False
    conciliations = Conciliations(
        collector_id = 2,
        conciliations_type = conciliations_types,
        period = periods,
        amount = int(amounts),
        amount_collector= int(amount_collectors),
        difference_amounts = int(difference_amounts),
        conciliations_state = conciliations_state,
        created_at = datetime.now(pytz.timezone("America/Lima")),
        created_by = 1
    )
    session.add(conciliations)
    session.commit()
    session.refresh(conciliations)  
    return conciliations.id

def insert_conciliation_files(session, conciliation_ids, conciliations_file_types, file_paths):
    conciliation_files = ConciliationFiles(
        conciliation_id = conciliation_ids,
        conciliation_files_type = conciliations_file_types,
        file_path = file_paths,
        created_at = datetime.now(pytz.timezone("America/Lima")),
        created_by = 1
        
    )
    session.add(conciliation_files)
    session.commit()
    
