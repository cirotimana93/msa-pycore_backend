from app.digital.concentratorIP.utils import (
    ensure_output_dir
)
from app.digital.concentratorIP.database import (
    get_total_ip_count,
    get_ip_data,
    save_to_database
)
from app.digital.concentratorIP.email_handler import (
    send_email_with_results,
    send_empty_results_email
)
from app.digital.concentratorIP.analysis import analyze_similar_emails
from app.digital.concentratorIP.concentratorIP_SQL import query
from app.common.database import engine_azure

def get_main():
    try:
        # configuracion inicial
        engine = engine_azure
        output_dir = ensure_output_dir('concentratorip/attachments')
        
        # obtener datos
        df = get_ip_data(engine, query)
        total_ip = get_total_ip_count(engine)
        print(f"Total de registros: {total_ip}")
        
        if len(df) > 0:
            # analisis de datos
            df = analyze_similar_emails(df)
            
            # enviar resultados
            send_email_with_results(df, total_ip, output_dir)
            save_to_database(df, total_ip, len(df))
        else:
            # caso sin resultados
            send_empty_results_email(total_ip)
            save_to_database(None, total_ip, 0)
            
        return True
        
    except Exception as e:
        print(f"Ocurrio un error: {e}")
        return False


