import asyncio
import pandas as pd
import pytz
from datetime import datetime
from app.common.database import engine_azure
from app.digital.kashio.kashio_sql import get_query
from app.digital.kashio.utils import *
from app.digital.kashio.email_handler import *
from app.digital.kashio.database import *
from app.common.database import get_dts_session
from app.digital.kashio.s3_utils import *


def get_token_with_retries(max_retries=10):
    for attempt in range(1, max_retries + 1):
        try:
            print(f"----> Intentando obtener token (intento {attempt})...")
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None

            if loop and loop.is_running():
                # Si ya hay un loop corriendo, usa create_task y run_until_complete
                token = loop.run_until_complete(get_token())
            else:
                token = asyncio.run(get_token())

            if token:
                print("----> Token obtenido correctamente.")
                return token
        except Exception as e:
            print(f"----> Error al obtener token en intento {attempt}: {e}")
    print("----> No se pudo obtener el token despues de varios intentos.")
    return None

def process_data_kashio(period='DIA', date_param=None):
    s3_client = get_s3_client_with_role()
    token = get_token_with_retries()
    if not token:
        print("----> Proceso cancelado por falta de token.")
        return

    try:
        print("###INICIANDO DESCARGA DE .JSON PARA KASHIO###")
        get_data_kashio(token, period, date_param)
    except Exception as e:
        print(f"----> Error ejecutando get_data_kashio: {e}")
        return

    try:
        print("###INICIANDO JSON A EXCEL PARA KASHIO###")
        json_excel()
    except Exception as e:
        print(f"----> Error ejecutando json_excel: {e}")
        return

    try:
        # Obtener archivos de S3 en lugar del sistema de archivos local
        s3_prefix = "digital/collectors/kashio/input/"
        s3_files = list_files_in_s3(s3_prefix)
        
        dataframes = []
        
        for s3_key in s3_files:
            if s3_key.endswith('.xlsx') and '/input/processed/' not in s3_key:
                try:
                    content = read_file_from_s3(s3_key)
                    with BytesIO(content) as excel_data:
                        df = pd.read_excel(excel_data)
                        if 'ID ORDEN DE PAGO' in df.columns:
                            df['ID ORDEN DE PAGO'] = (
                                df['ID ORDEN DE PAGO']
                                .str.replace('-ATP', '', regex=False)
                                .str.replace('-', '.', regex=False)
                            )
                        dataframes.append(df)
                    
                    # Mover a processed
                    # delete_file_from_s3(s3_key)
                    if '/input/' in s3_key and '/input/processed/' not in s3_key:
                        new_key = s3_key.replace('/input/', '/input/processed/', 1)
                        s3_client.copy_object(
                            Bucket=Config.S3_BUCKET,
                            CopySource={'Bucket': Config.S3_BUCKET, 'Key': s3_key},
                            Key=new_key
                        )
                        delete_file_from_s3(s3_key)
                    
                except Exception as e:
                    print(f"Error al procesar {s3_key}: {e}")

        if dataframes:
            consolidated_df = pd.concat(dataframes, ignore_index=True)
            
            # Guardar en S3
            current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d_%H%M') + '00'
            output_key = f"digital/collectors/kashio/output/Kashio_Liq_Consolidado_{current_time}.csv"
            
            with BytesIO() as buffer:
                consolidated_df.to_csv(buffer, index=False, encoding='utf-8')
                buffer.seek(0)
                upload_file_to_s3(buffer.getvalue(), output_key)
            
            print(f"Archivo de kashio guardado exitosamente en S3: {output_key}")
        else:
            print("No se encontraron archivos Excel para consolidar.")

    except Exception as e:
        print(f"----> Error procesando datos Kashio: {e}")


def get_data_calimaco(period='DIA', date_param=None):
    try:
        engine = engine_azure
        query = get_query(period, date_param)
        df = pd.read_sql(query, engine)
        df = rename_columns(df)

        current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d_%H%M') + '00'
        output_key = f"digital/collectors/calimaco/output/BO_Calimaco_Consolidado_kashio_{current_time}.csv"
        
        with BytesIO() as buffer:
            df.to_csv(buffer, index=False)
            buffer.seek(0)
            upload_file_to_s3(buffer.getvalue(), output_key)

        print(f"Archivo de calimaco guardado exitosamente en S3: {output_key}")
    except Exception as e:
        print(f"----> Error en get_data_calimaco: {e}")


def conciliation_data(period='DIA', date_param=None):
    try:
        
        # Obtener archivos más recientes de S3
        s3_client = get_s3_client_with_role()
        calimaco_prefix = "digital/collectors/calimaco/output/BO_Calimaco_Consolidado_kashio"
        kashio_prefix = "digital/collectors/kashio/output/Kashio_Liq_Consolidado"
        
        calimaco_key = get_latest_file_from_s3(calimaco_prefix)
        kashio_key = get_latest_file_from_s3(kashio_prefix)

        if not calimaco_key or not kashio_key:
            print("No se encontraron archivos para conciliar")
            return
        
        print(f"Procesando archivo Calimaco: {calimaco_key}")
        print(f"Procesando archivo Kashio: {kashio_key}")

        # df1_Calimaco = pd.read_csv(calimaco_path, encoding='utf-8', low_memory=False)
        # df2_Kashio = pd.read_csv(kashio_path, encoding='utf-8', low_memory=False)
        
        # Leer archivos directamente desde S3
        calimaco_content = read_file_from_s3(calimaco_key)
        kashio_content = read_file_from_s3(kashio_key)

        df1_Calimaco = pd.read_csv(BytesIO(calimaco_content), encoding='utf-8', low_memory=False)
        df2_Kashio = pd.read_csv(BytesIO(kashio_content), encoding='utf-8', low_memory=False)

        df1_Calimaco = df1_Calimaco[['ID', 'Fecha de modificación', 'Estado', 'Usuario', 'Cantidad', 'ID externo']]
        df1_Calimaco['ID'] = df1_Calimaco['ID'].astype(str)
        df1_Calimaco['Usuario'] = df1_Calimaco['Usuario'].astype(str)
        df1_Calimaco['Data'] = "--->"

        df2_Kashio = df2_Kashio[['FECHA DE CREACIÓN', 'ID ORDEN DE PAGO', 'ESTADO', 'TOTAL']]
        df2_Kashio['ID ORDEN DE PAGO'] = df2_Kashio['ID ORDEN DE PAGO'].astype(str)

        df1_Calimaco_cond1 = df1_Calimaco[df1_Calimaco['Estado'].isin(['Denegado', 'Nuevo'])]
        df2_Kashio_cond1 = df2_Kashio[df2_Kashio['ESTADO'].isin(['Pagado', 'Expirado'])]
        conciliacion_cond1 = pd.merge(
            df1_Calimaco_cond1,
            df2_Kashio_cond1,
            left_on='ID',
            right_on='ID ORDEN DE PAGO',
            how='inner',
            indicator=True
        )

        df1_Calimaco_cond2 = df1_Calimaco[df1_Calimaco['Estado'] == 'Válido']
        df2_Kashio_cond2 = df2_Kashio[df2_Kashio['ESTADO'].isin(['Pagado', 'Expirado'])]        
        conciliacion_cond2 = pd.merge(
            df1_Calimaco_cond2,
            df2_Kashio_cond2,
            left_on='ID',
            right_on='ID ORDEN DE PAGO',
            how='inner',
            indicator=True
        )

        duplicados_df2_Kashio = df2_Kashio[df2_Kashio.duplicated(subset=["ID ORDEN DE PAGO"], keep=False)]
        
        approvals_df_calimaco = df1_Calimaco[df1_Calimaco['Estado'] == 'Válido']
        approvals_df_kashio = df2_Kashio[df2_Kashio['ESTADO'] == 'Pagado']
        
        # Guardar resultado en S3
        current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d_%H%M') + '00'
        output_key = f"digital/apps/total-secure/conciliaciones/Conciliacion_completa_Kashio_{current_time}.xlsx"
        
        with BytesIO() as buffer:
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                conciliacion_cond1.to_excel(writer, sheet_name='Cambios_de_Estado', index=False)
                conciliacion_cond2.to_excel(writer, sheet_name='Operaciones_Conciliadas', index=False)
                duplicados_df2_Kashio.to_excel(writer, sheet_name="Operaciones_Duplicadas", index=False)
            buffer.seek(0)
            upload_file_to_s3(buffer.getvalue(), output_key)

        print(f"Archivo de conciliacion creado exitosamente en S3: {output_key}")
        
        ##conciliadas_df = pd.read_excel(output_key, sheet_name="Operaciones_Conciliadas")
        conciliacion_content = read_file_from_s3(output_key)
        conciliadas_df = pd.read_excel(BytesIO(conciliacion_content), sheet_name="Operaciones_Conciliadas")
        amount_calimaco = round(conciliadas_df["Cantidad"].sum(), 2)
        amount_kashio = round(conciliadas_df["TOTAL"].sum(), 2)

        print(f"amount_calimaco: {amount_calimaco}")
        print(f"amount_kashio: {amount_kashio}")
        
        metricas = {
            "total_calimaco": len(df1_Calimaco),
            "total_kashio": len(df2_Kashio),
            "aprobados_calimaco": len(approvals_df_calimaco),
            "aprobados_kashio": len(approvals_df_kashio),
            "recaudacion_calimaco": round(approvals_df_calimaco['Cantidad'].sum(), 2),
            "recaudacion_kashio": round(approvals_df_kashio['TOTAL'].sum(), 2),
            "conciliados_total": len(conciliadas_df),
            "conciliados_monto_calimaco": round(conciliadas_df["Cantidad"].sum(), 2),
            "conciliados_monto_kashio": round(conciliadas_df["TOTAL"].sum(), 2)
        }
        
        
        print("enviando correo con resultados...")
        # send_email_with_results(output_file, amount_calimaco, amount_kashio)
        
        if period.upper() == 'MES':
            conciliations_type = 2
            # ejemplo: si date_param es '062025' (junio 2025), el formato sera '062025'
            if date_param:
                ##period_db = date_param
                period_db = f"{date_param[2:]}{date_param[:2]}"
                period_email = f"{date_param[:2]}-{date_param[2:]}"
                send_email_with_results_month(output_key, metricas, period_email)
            else:
                ##period_db = datetime.now(pytz.timezone("America/Lima")).strftime('%m%Y')
                period_db = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m')
                period_email = datetime.now(pytz.timezone("America/Lima")).strftime('%m-%Y')
                send_email_with_results_month(output_key, metricas, period_email)
        else:
            ##send_email_with_results(output_key, amount_calimaco, amount_kashio)
            conciliations_type = 1
            # ejemplo: si date_param es '30062025' (30 junio 2025), el formato sera '30062025'
            if date_param:
                ##period_db = date_param
                period_db = f"{date_param[4:]}{date_param[2:4]}{date_param[:2]}"
                period_email = f"{date_param[:2]}-{date_param[2:4]}-{date_param[4:]}"
                send_email_with_results(output_key, metricas, period_email)
            else:
                ##period_db = (datetime.now(pytz.timezone("America/Lima")) - timedelta(days=1)).strftime('%d%m%Y')
                period_db = (datetime.now(pytz.timezone("America/Lima")) - timedelta(days=1)).strftime('%Y%m%d')
                period_email = (datetime.now(pytz.timezone("America/Lima")) - timedelta(days=1)).strftime('%d-%m-%Y')
                send_email_with_results(output_key, metricas, period_email)


        # 1. Mover archivos y obtener las rutas finales
        # Kashio
        new_kashio_key = kashio_key.replace('/output/', '/output/processed/', 1)
        s3_client.copy_object(
            Bucket=Config.S3_BUCKET,
            CopySource={'Bucket': Config.S3_BUCKET, 'Key': kashio_key},
            Key=new_kashio_key
        )
        delete_file_from_s3(kashio_key)

        # Calimaco
        new_calimaco_key = calimaco_key.replace('/output/', '/output/processed/', 1)
        s3_client.copy_object(
            Bucket=Config.S3_BUCKET,
            CopySource={'Bucket': Config.S3_BUCKET, 'Key': calimaco_key},
            Key=new_calimaco_key
        )
        delete_file_from_s3(calimaco_key)

        # Conciliacion
        new_output_key = output_key.replace('/conciliaciones/', '/conciliaciones/processed/', 1)
        s3_client.copy_object(
            Bucket=Config.S3_BUCKET,
            CopySource={'Bucket': Config.S3_BUCKET, 'Key': output_key},
            Key=new_output_key
        )
        delete_file_from_s3(output_key)

        # 2. Insertar en la base de datos las rutas finales
        with next(get_dts_session()) as session:
            conciliation_id = insert_conciliations(
                session,
                conciliations_type,  
                period_db,
                amount_calimaco,
                amount_kashio
            )

            insert_conciliation_files(
                session,
                conciliation_id,
                1, 
                f"s3://{Config.S3_BUCKET}/{new_calimaco_key}"
            )
            insert_conciliation_files(
                session,
                conciliation_id,
                1, 
                f"s3://{Config.S3_BUCKET}/{new_kashio_key}"
            )
            insert_conciliation_files(
                session,
                conciliation_id,
                2, 
                f"s3://{Config.S3_BUCKET}/{new_output_key}"
            )
            session.commit()             

    except Exception as e:
        print(f"----> Error en conciliation_data: {e}")

