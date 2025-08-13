import asyncio
import pandas as pd
import pytz
from datetime import datetime
from app.common.database import engine_azure
from app.digital.kushki.kushki_sql import get_query
from app.digital.kushki.utils import *
from app.digital.kushki.email_handler import *
from app.digital.kushki.database import *
from app.common.database import get_dts_session
from app.digital.kushki.s3_utils import *



def process_data_kushki(period='DIA', date_param=None):
    s3_client = get_s3_client_with_role()
    try:
        print("####INICIANDO PROCESO PARA OBETENER TOKEN#####")
        token = asyncio.run(get_token_kushki())
        if not token:
            print("----> Proceso cancelado por falta de token.")
            return
    except Exception as e:
        print(f"----> Error obteniendo token: {e}")
        return

    try:
        print("###INICIANDO DESCARGA DE .JSON PARA kushki###")
        get_data_kushki(token, period, date_param)
    except Exception as e:
        print(f"----> Error ejecutando get_data_kushki: {e}")
        return

    try:
        print("###INICIANDO JSON A EXCEL PARA kushki###")
        json_excel_kushki()
    except Exception as e:
        print(f"----> Error ejecutando json_excel_kushki: {e}")
        return
    
    try:
        s3_prefix = "digital/collectors/kushki/input/"
        s3_files = list_files_in_s3(s3_prefix)
        
        dataframes = []
        
        for s3_key in s3_files:
            if s3_key.endswith('.xlsx') and '/input/processed/' not in s3_key:
                try:
                    content = read_file_from_s3(s3_key)
                    with BytesIO(content) as excel_data:
                        df = pd.read_excel(excel_data, dtype={'ticket_number': str, 'external_id': str})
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
            output_key = f"digital/collectors/kushki/output/Kushki_Liq_Consolidado_{current_time}.xlsx"
            
            with BytesIO() as buffer:
                consolidated_df.to_excel(buffer, index=False)
                buffer.seek(0)
                upload_file_to_s3(buffer.getvalue(), output_key)
                
            #download_file_from_s3_to_local(output_key)##para pruebitas lo guardo en local
            print(f"Archivo de kushki guardado exitosamente en S3: {output_key}")
        else:
            print("No se encontraron archivos Excel para consolidar.")

    except Exception as e:
        print(f"----> Error procesando datos kushki: {e}")
        

def get_data_calimaco(period='DIA', date_param=None):
    try:
        engine = engine_azure
        query = get_query(period, date_param)
        df = pd.read_sql(query, engine)
        df = rename_columns(df)

        current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d_%H%M') + '00'
        output_key = f"digital/collectors/calimaco/output/BO_Calimaco_Consolidado_Kushki_{current_time}.xlsx"
        
        with BytesIO() as buffer:
            df.to_excel(buffer, index=False)
            buffer.seek(0)
            upload_file_to_s3(buffer.getvalue(), output_key)
        
        #download_file_from_s3_to_local(output_key)##para pruebitas lo guardo en local
        print(f"Archivo de calimaco guardado exitosamente en S3: {output_key}")
    except Exception as e:
        print(f"----> Error en get_data_calimaco: {e}")
        
def conciliation_data(period='DIA', date_param=None):
    try:
        
        # archivos de donde se alimentaran los df
        s3_client = get_s3_client_with_role()
        calimaco_prefix = "digital/collectors/calimaco/output/BO_Calimaco_Consolidado_Kushki"
        kushki_prefix = "digital/collectors/kushki/output/Kushki_Liq_Consolidado"

        calimaco_key = get_latest_file_from_s3(calimaco_prefix)
        kushki_key = get_latest_file_from_s3(kushki_prefix)

        if not calimaco_key or not kushki_key:
            print("No se encontraron archivos para conciliar")
            return
        
        print(f"###----> Procesando archivo Calimaco: {calimaco_key} <----###")
        print(f"###----> Procesando archivo Kushki: {kushki_key} <----###")
        
        # leer archivos directamente desde S3
        calimaco_content = read_file_from_s3(calimaco_key)
        kushki_content = read_file_from_s3(kushki_key)
        
        df1 = pd.read_excel(BytesIO(calimaco_content), dtype={'ID': str, 'Usuario': str})
        df2 = pd.read_excel(BytesIO(kushki_content), dtype={'ticket_number': str, 'external_id': str})

        df1 = df1[['ID', 'Fecha de modificación', 'Estado', 'Usuario', 'Cantidad', 'ID externo']]
        df1['ID'] = df1['ID'].astype(str) 
        df1['Usuario'] = df1['Usuario'].astype(str) 
        df1['Data'] = "--->"
        
        df2 = df2[['ticket_number', 'external_id', 'request_amount', 'transaction_status', 'created']]
        df2['ticket_number'] = df2['ticket_number'].astype(str)
        df2['external_id'] = df2['external_id'].astype(str)
        ##df2['created'] = pd.to_datetime(df2['created']).dt.date

        # # cambio de estado no usado
        # df1_cond1 = df1[df1['Estado'].isin(['Denegado', 'Nuevo'])]
        # df2_cond1 = df2[df2['Estado'].isin(['Liquidado','Autorizado'])]
        # conciliacion_cond1 = pd.merge(
        # df1_cond1,
        # df2_cond1,
        # left_on='ID',
        # right_on='Id Operación Comercio',
        # how='inner',
        # indicator=True)

        # Condicion 1: calimaco vs kushki x estado "Válido" y "APPROVAL"
        df1_cond2 = df1[df1['Estado'] == 'Válido']
        df2_cond2 = df2[df2['transaction_status'].isin (['APPROVAL'])]
        conciliacion_cond2 = pd.merge(
        df1_cond2,
        df2_cond2,
        left_on='ID',
        right_on='external_id',
        how='inner',
        indicator=True)

        
        approvals_df_kushki = df2[df2['transaction_status'] == 'APPROVAL']
        approvals_df_calimaco = df1[df1['Estado'] == 'Válido']
        
        #duplicadas
        duplicados_df2 = approvals_df_kushki[approvals_df_kushki.duplicated(subset=['ticket_number'], keep=False)]
        
        # Guardar resultado en S3
        current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d_%H%M') + '00'
        output_key = f"digital/apps/total-secure/conciliaciones/Conciliacion_completa_kushki_{current_time}.xlsx"

        with BytesIO() as buffer:
            with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
                #conciliacion_cond1.to_excel(writer, sheet_name='Cambios_de_Estado', index=False)
                conciliacion_cond2.to_excel(writer, sheet_name='Operaciones_Conciliadas', index=False)
                duplicados_df2.to_excel(writer, sheet_name='Operaciones_Duplicadas', index=False)
            buffer.seek(0)
            upload_file_to_s3(buffer.getvalue(), output_key)
        
        #download_file_from_s3_to_local(output_key)##para pruebitas lo guardo en local
        print(f"Archivo de conciliacion guardado exitosamente en S3: {output_key}")
        
        ##analisamos igualdades
        conciliacion_content = read_file_from_s3(output_key)
        conciliadas_df = pd.read_excel(BytesIO(conciliacion_content), sheet_name="Operaciones_Conciliadas")
        print("#####################################################")
        print(f"Total de registros en calimaco: {len(df1)}")
        print(f"Total de registros en kushki: {len(df2)}")
        print("#####################################################")
        print(f"Total de registros aprobados en calimaco: {len(approvals_df_calimaco)}")
        print(f"Total de registros aprobados en kushki: {len(approvals_df_kushki)}")
        print("#####################################################")
        print(f"Recaudacion total para registros aprobados en calimaco: S/. {round(approvals_df_calimaco['Cantidad'].sum(),2)}")
        print(f"Recaudacion total para registros aprobados en kushki: S/. {round(approvals_df_kushki['request_amount'].sum(),2)}")
        print("#####################################################")
        print(f"Total de registros conciliados: {len(conciliadas_df)}")
        print("#####################################################")
        
        amount_calimaco = round(conciliadas_df["Cantidad"].sum(), 2)
        amount_kushki = round(conciliadas_df["request_amount"].sum(), 2)

        print(f"Recaudacion en Calimaco: S/. {amount_calimaco}")
        print(f"Recaudacion en Kushki: S/. {amount_kushki}")
        
        metricas = {
            "total_calimaco": len(df1),
            "total_kushki": len(df2),
            "aprobados_calimaco": len(approvals_df_calimaco),
            "aprobados_kushki": len(approvals_df_kushki),
            "recaudacion_calimaco": round(approvals_df_calimaco['Cantidad'].sum(), 2),
            "recaudacion_kushki": round(approvals_df_kushki['request_amount'].sum(), 2),
            "conciliados_total": len(conciliadas_df),
            "conciliados_monto_calimaco": round(conciliadas_df["Cantidad"].sum(), 2),
            "conciliados_monto_kushki": round(conciliadas_df["request_amount"].sum(), 2)
        }
        

        print("enviando correo con resultados...")
        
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
            ##send_email_with_results(output_key, amount_calimaco, amount_kushki)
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
        # kushki
        new_kushki_key = kushki_key.replace('/output/', '/output/processed/', 1)
        s3_client.copy_object(
            Bucket=Config.S3_BUCKET,
            CopySource={'Bucket': Config.S3_BUCKET, 'Key': kushki_key},
            Key=new_kushki_key
        )
        delete_file_from_s3(kushki_key)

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

        ##2. insertar en la base de datos las rutas finales
        with next(get_dts_session()) as session:
            conciliation_id = insert_conciliations(
                session,
                conciliations_type,  
                period_db,
                amount_calimaco,
                amount_kushki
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
                f"s3://{Config.S3_BUCKET}/{new_kushki_key}"
            )
            insert_conciliation_files(
                session,
                conciliation_id,
                2, 
                f"s3://{Config.S3_BUCKET}/{new_output_key}"
            )
            session.commit()
            
    except Exception as e:
        print(f"----> Error en conciliation_data para kushki: {e}")

if __name__ == "__main__":
    period = 'DIA'  
    date_param = None  
    
    print("### INICIANDO PROCESO DE KUSHKI ###")
    process_data_kushki(period, date_param)
    
    print("### INICIANDO PROCESO DE CALIMACO ###")
    get_data_calimaco(period, date_param)
    
    print("### INICIANDO PROCESO DE CONCILIACION ###")
    conciliation_data(period, date_param)
    
    print("### PROCESO COMPLETADO ###")