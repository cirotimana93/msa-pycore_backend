from app.digital.DNIcorrelatives.utils import (
    ensure_output_dir
)
from app.digital.DNIcorrelatives.database import (
    get_total_dni_count,
    get_dni_data,
    save_to_database
)
from app.digital.DNIcorrelatives.email_handler import (
    send_email_with_results,
    send_empty_results_email
)
from app.digital.DNIcorrelatives.analysis import analyze_correlative_dnis
from app.digital.DNIcorrelatives.DNIcorrelatives_SQL import query
from app.common.database import engine_azure

def get_main():
    try:
        
        # configuracion inicial
        engine = engine_azure
        output_dir = ensure_output_dir('correlativedni/attachments')
        
        # obtener datos
        df = get_dni_data(engine, query)
        total_dni = get_total_dni_count(engine)
        print(f"Total de registros: {total_dni}")
        
        if len(df) > 0:
            # analisis de datos
            df_final = analyze_correlative_dnis(df)
            
            # enviar resultados
            send_email_with_results(df_final, total_dni, output_dir)
            save_to_database(df_final, total_dni, len(df_final))
        else:
            # caso sin resultados
            send_empty_results_email(total_dni)
            save_to_database(None, total_dni, 0)
            
        return True
        
    except Exception as e:
        print(f"Ocurrio un error: {e}")
        return False

