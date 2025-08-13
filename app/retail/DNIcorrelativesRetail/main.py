from app.retail.DNIcorrelativesRetail.utils import (
    ensure_output_dir
)
from app.retail.DNIcorrelativesRetail.file_handler import (
    get_latest_retail_file,
    read_retail_data,
    save_results_to_excel
)
from app.retail.DNIcorrelativesRetail.analysis import (
    find_correlative_dnis,
    filter_and_rename_groups,
    rename_columns
)
from app.retail.DNIcorrelativesRetail.database import save_to_database
from app.retail.DNIcorrelativesRetail.email_handler import (
    send_results_email,
    send_empty_results_email
)
from app.retail.common.s3_utils import *
from datetime import datetime
import pandas as pd
from io import BytesIO

def get_main():
    try:
        # Configuración inicial para S3
        input_prefix = 'retail/controls/dni-correlativo/reports/'
        output_prefix = 'retail/controls/dni-correlativo/'

        # Obtener el archivo más reciente de S3
        input_file_key = get_latest_file_from_s3(input_prefix)
        
        if not input_file_key:
            print("No se encontro archivo de entrada en S3.")
            send_empty_results_email(0)
            save_to_database(None, 0, 0)
            return False

        input_content = read_file_from_s3(input_file_key)
    
        df = pd.read_excel(BytesIO(input_content), dtype={"numero documento": str})
        total_registers = len(df)
        print(f"total de registros: {total_registers}")

        if len(df) > 0:
            # Análisis de datos
            df_dni = find_correlative_dnis(df)
            correlativos = filter_and_rename_groups(df_dni)
            correlativos = rename_columns(correlativos)

            # Guardar resultados en S3
            fecha_actual = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"DNICorrelativosRetail_{fecha_actual}.xlsx"
            output_file_key = output_prefix + filename
            save_dataframe_to_excel_s3(correlativos, output_file_key)
            send_results_email(output_file_key, correlativos, total_registers)
            save_to_database(correlativos, total_registers, len(correlativos))
        else:
            send_empty_results_email(total_registers)
            save_to_database(None, total_registers, 0)
            output_file_key = None

        # Mover archivos procesados en S3
        processed_input_key = input_file_key.replace(
            'retail/controls/dni-correlativo/reports/', 'retail/controls/dni-correlativo/processed/', 1
        )
        move_file_in_s3(input_file_key, processed_input_key)

        if output_file_key:
            processed_output_key = output_file_key.replace(
                'retail/controls/dni-correlativo/', 'retail/controls/dni-correlativo/processed/', 1
            )
            move_file_in_s3(output_file_key, processed_output_key)

        return True

    except Exception as e:
        print(f"ocurrio un error: {e}")
        return False
    

if __name__ == "__main__":
    get_main()