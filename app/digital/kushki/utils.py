import pandas as pd
import asyncio
from playwright.async_api import async_playwright
import requests
from datetime import datetime, timedelta
import json
import pytz
from app.config import Config
from io import BytesIO
import time
import os
from app.digital.kushki.s3_utils import *


def rename_columns(df):
    """renombra las columnas del dataframe"""
    return df.rename(columns={
        "id": "ID",
        "fecha": "Fecha",
        "estado": "Estado",
        "fecha_modificacion": "Fecha de modificación",
        "usuario": "Usuario",
        "email": "email",
        "cantidad": "Cantidad",
        "id_externo": "ID externo",
        "metodo": "Método",
        "respuesta": "Respuesta",
        "agente": "Agente",
        "fecha_registro": "Fecha de registro del jugador"
    })
    
def convert_utc_to_local(utc_str):
    if not utc_str:
        return None
    
    lima_tz = pytz.timezone("America/Lima")
    
    try:
        dt_utc = datetime.strptime(utc_str, "%Y-%m-%dT%H:%M:%S.%fZ")
    except ValueError:
        try:
            dt_utc = datetime.strptime(utc_str, "%Y-%m-%dT%H:%M:%S")
        except ValueError as e:
            print(f"Formato de fecha no reconocido: {utc_str} - Error: {str(e)}")
            return None
    
    dt_utc = dt_utc.replace(tzinfo=pytz.UTC)
    dt_local = dt_utc.astimezone(lima_tz)
    
    return dt_local.replace(microsecond=0).strftime("%Y-%m-%d %H:%M:%S")

def extract_external_id(metadata):
    if not metadata:
        return ""
    
    try:
        if isinstance(metadata, str):
            import ast
            metadata = ast.literal_eval(metadata)
        
        if 'externalID' in metadata:
            return str(metadata['externalID'])
        
        if 'operationId' in metadata:
            operation_id = str(metadata['operationId'])
            
            if operation_id.endswith('-ATP'):
                operation_id = operation_id[:-4]
            operation_id = operation_id.replace('-', '.')
            
            return operation_id
        
        return ""
    
    except:
        return ""



async def get_token_kushki():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, slow_mo=50)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )

        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        page = await context.new_page()
        token_found = None

        async def handle_request(route, request):
            nonlocal token_found
            headers = request.headers
            if 'authorization' in headers and not token_found:
                token_found = headers['authorization']
            await route.continue_()

        await context.route("**", handle_request)

        await page.goto("https://console.kushkipagos.com/auth", wait_until="networkidle")

        # Login
        await page.fill('input[name="username"], input[type="email"], input[type="text"]', Config.USER_NAME_KUSHKI)
        await page.fill('input[name="password"]', Config.PASSWORD_KUSHKI)
        await page.click('button[type="submit"], #kc-login')

        # Esperar captura del token
        for _ in range(30):
            if token_found:
                break
            await asyncio.sleep(1)

        await browser.close()

        if token_found:
            print("[✔] Token capturado:", token_found)
        else:
            print("[!] No se encontro token.")

        return token_found


    
def get_data_kushki(token, period='DIA', date_param=None):
    lima_tz = pytz.timezone("America/Lima")
    now = datetime.now(lima_tz)

    if period.upper() == 'MES':
        if not date_param:
            mes = now.month
            anio = now.year
        else:
            mes = int(date_param[:2])
            anio = int(date_param[2:])
        start_date = datetime(anio, mes, 1, tzinfo=lima_tz)
        if mes == 12:
            end_date = datetime(anio + 1, 1, 1, tzinfo=lima_tz) - timedelta(seconds=1)
        else:
            end_date = datetime(anio, mes + 1, 1, tzinfo=lima_tz) - timedelta(seconds=1)
    else:
        if not date_param:
            start_date = now - timedelta(days=1)
        else:
            fmt = '%d%m%Y' if len(date_param) == 8 else '%d%m%y'
            start_date = datetime.strptime(date_param, fmt).replace(tzinfo=lima_tz)
        end_date = start_date + timedelta(days=1)
        
    print(f"--- Descargando transacciones con fechas iniciales del: {start_date} al {end_date} ---")

    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": token
    }

    url = "https://api.kushkipagos.com/analytics/v1/admin/merchant/search"
    limit = 250

    current = start_date
    while current < end_date:
        from_dt = current.replace(hour=0, minute=0, second=0)
        to_dt = (current + timedelta(days=1)).replace(hour=0, minute=0, second=0)

        from_date = from_dt.strftime("%Y-%m-%dT%H:%M:%S")
        to_date = to_dt.strftime("%Y-%m-%dT%H:%M:%S")

        print(f"--- Descargando transacciones del {from_date} al {to_date} ---")

        all_data = []
        offset = 0

        while True:
            body = {
                "filter": {},
                "from": from_date,
                "limit": limit,
                "offset": offset,
                "rangeAmount": {},
                "sort": {
                    "field": "created",
                    "order": "desc"
                },
                "text": "",
                "timeZone": "-05:00",
                "to": to_date
            }

            max_retries = 5
            for intento in range(max_retries):
                try:
                    response = requests.post(url, headers=headers, json=body, timeout=120)
                    if response.status_code == 200:
                        data = response.json()
                        if isinstance(data, dict) and 'data' in data:
                            registros = data['data']
                        else:
                            registros = data
                        if not registros:
                            break
                        all_data.extend(registros)
                        print(f"Descargados {len(registros)} registros (offset {offset})")
                        if len(registros) < limit:
                            break
                        offset += limit
                        break  # exito, salimos del bucle de reintentos
                    elif response.status_code == 504:
                        print(f"[✖] Error 504 (timeout) en offset {offset}. Reintentando intento {intento+1}/{max_retries}...")
                        if intento < max_retries - 1:
                            time.sleep(5)
                            continue
                        else:
                            print("[✖] Fallo definitivo por timeout en este bloque/offset.")
                            break
                    else:
                        print(f"[✖] Error {response.status_code}: {response.text}")
                        break
                except Exception as e:
                    print(f"[✖] Excepcion durante descarga: {e}")
                    if intento < max_retries - 1:
                        time.sleep(5)
                        continue
                    else:
                        print("[✖] Fallo definitivo por excepción en este bloque/offset.")
                        break
            if (not registros or 
                response.status_code != 200 or 
                len(registros) < limit):
                break

        # Guardar todos los datos descargados en un solo archivo JSON en S3
        if all_data:
            file_key = f"digital/collectors/kushki/input/response_{current.strftime('%Y%m%d')}.json"
            upload_file_to_s3(json.dumps(all_data, ensure_ascii=False).encode("utf-8"), file_key)
            print(f"[✔] Archivo guardado en S3: {file_key}")
            ##download_file_from_s3_to_local(file_key) ##comentar solo e spara pruebas

        current += timedelta(days=1)
        
        
def json_excel_kushki():
    print("####### Procesando archivos JSON a Excel de Kushki #######")
    prefix = "digital/collectors/kushki/input/"
    files = list_files_in_s3(prefix)

    for file_key in files:
        if not file_key.endswith(".json") or "/input/processed/" in file_key:
            continue

        print(f"**** Procesando {file_key}...")
        content = read_file_from_s3(file_key)
        data = json.loads(content.decode("utf-8"))

        ##data = data.get("data") or data.get("results") or []
        # Solo usa .get si es dict, si es lista úsala directamente
        if isinstance(data, dict):
            data = data.get("data") or data.get("results") or []
        elif isinstance(data, list):
            pass  # data ya es la lista de registros
        else:
            data = []

        if not data or not isinstance(data, list):
            print("No hay datos validos para procesar.")
            continue

        rows = []
        for item in data:
            source = item.get("_source", {})
            metadata = source.get("metadata", {})
            
            row = {
                "ticket_number": source.get("ticket_number", ""),
                "external_id": extract_external_id(metadata),
                "approval_code": source.get("approval_code", ""),
                "payment_method": source.get("payment_method", ""),
                "payment_submethod_type": source.get("payment_submethod_type", ""),
                "channel": source.get("channel", ""),
                "created": convert_utc_to_local(source.get("created")) if source.get("created") else None,
                "merchant_id": source.get("merchant_id", ""),
                "merchant_name": source.get("merchant_name", ""),
                "response_code": source.get("response_code", ""),
                "response_text": source.get("response_text", ""),
                "transaction_status": source.get("transaction_status", ""),
                "card_country": source.get("card_country", ""),
                "card_holder_name": source.get("card_holder_name", ""),
                "payment_brand": source.get("payment_brand", ""),
                "transaction_type": source.get("transaction_type", ""),
                "currency_code": source.get("currency_code", ""),
                "sale_ticket_number": source.get("sale_ticket_number", ""),
                "masked_credit_card": source.get("masked_credit_card", ""),
                "approved_transaction_amount": source.get("approved_transaction_amount", ""),
                "subtotal_iva": source.get("subtotal_iva", ""),
                "subtotal_iva0": source.get("subtotal_iva0", ""),
                "ice_value": source.get("ice_value", ""),
                "iva_value": source.get("iva_value", ""),
                "taxes": source.get("taxes", ""),
                "number_of_months": source.get("number_of_months", ""),
                "metadata": source.get("metadata", ""),
                "subscription_id": source.get("subscription_id", ""),
                "subscription_metadata": source.get("subscription_metadata", ""),
                "bank_name": source.get("bank_name", ""),
                "document_number": source.get("document_number", ""),
                "retry": source.get("retry", ""),
                "retry_count": source.get("retry_count", ""),
                "processor_name": source.get("processor_name", ""),
                "recap": source.get("recap", ""),
                "pin": source.get("pin", ""),
                "client_name": source.get("client_name", ""),
                "identification": source.get("identification", ""),
                "issuing_bank": source.get("issuing_bank", ""),
                "security_code": source.get("security_code", ""),
                "secure_message": source.get("secure_message", ""),
                "card_type": source.get("card_type", ""),
                "acquirer_bank": source.get("acquirer_bank", ""),
                "request_amount": source.get("request_amount", ""),
                "processor_code": source.get("processor_code", ""),
                "processor_message": source.get("processor_message", ""),
                "processor_payment_point": source.get("processor_payment_point", ""),
                "transaction_card_id": source.get("transaction_card_id", ""),
                "transaction_cycle": source.get("transaction_cycle", ""),
                "email": source.get("contact_details", {}).get("email"),
                "phone_number": source.get("phone_number", ""),
                "completed": source.get("completed", "")
            }
            rows.append(row)

        df = pd.DataFrame(rows)

        # guardar Excel en memoria
        excel_buffer = BytesIO()
        df.to_excel(excel_buffer, index=False)
        excel_buffer.seek(0)
        
        ## Guardar el .xlsx en input/
        output_key = file_key.replace(".json", ".xlsx")
        upload_file_to_s3(excel_buffer.read(), output_key)
        
        ###solo para pruebitas
        #download_file_from_s3_to_local(output_key) ###solo d elocal como pruebita

        # mover el .json a input/processed/
        processed_key = file_key.replace("input/", "input/processed/", 1)
        upload_file_to_s3(content, processed_key)
        delete_file_from_s3(file_key)

        print(f"#### Procesado: {file_key} -> {output_key} y movido a {processed_key}")

    print("########******* Todos los archivos de .JSON a .XLSX procesados. *******########")
    

def merge_excel_files(input_folder, output_file):

    filtered_dfs = []
    
    print("Procesando archivos...")
    
    for filename in os.listdir(input_folder):
        if filename.endswith('.xlsx'):
            file_path = os.path.join(input_folder, filename)
            
            # Leer archivo asegurando que ticket_number sea texto
            try:
                df = pd.read_excel(file_path, dtype={'ticket_number': str})
                
                # Verificar columnas requeridas
                if not all(col in df.columns for col in ['transaction_status', 'ticket_number']):
                    print(f"⚠️ Archivo {filename} no tiene las columnas requeridas - SKIP")
                    continue
                
                # Filtrar solo APPROVALs
                df_approvals = df[df['transaction_status'] == 'APPROVAL']
                filtered_dfs.append(df_approvals)
                
                print(f"✓ {filename}: {len(df)} registros → {len(df_approvals)} APPROVALs")
                
            except Exception as e:
                print(f"⚠️ Error procesando {filename}: {str(e)}")
                continue
    
    if not filtered_dfs:
        print("\n❌ No se encontraron archivos válidos con datos APPROVAL")
        return
    
    # Combinar todos los DataFrames filtrados
    combined_df = pd.concat(filtered_dfs, ignore_index=True)
    
    print(f"\n✅ Total APPROVALs antes de eliminar duplicados: {len(combined_df)}")
    
    # Eliminar duplicados manteniendo el primer registro
    final_df = combined_df.drop_duplicates(subset=['ticket_number'], keep='first')
    
    print(f"✅ Registros únicos después de eliminar duplicados: {len(final_df)}")
    print(f"🚮 Registros eliminados por duplicados: {len(combined_df) - len(final_df)}")
    
    # Guardar resultado
    final_df.to_excel(output_file, index=False)
    print(f"\n💾 Archivo final guardado en: {output_file}")


# # Ejemplo de uso
# if __name__ == "__main__":
#     input_folder = r"C:\Users\ciro.timana\Documents\GitLab\ms-pf-pycore\debug_output"
#     output_file = r"C:\Users\ciro.timana\Documents\GitLab\ms-pf-pycore\debug_output\combined_output.xlsx"
    
#     merge_excel_files(input_folder, output_file)


if __name__ == "__main__":
    token = asyncio.run(get_token_kushki())
    if token:
        #get_data_kushki(token, period='MES', date_param='072025')
        get_data_kushki(token)
        json_excel_kushki()