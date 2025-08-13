import pandas as pd
import asyncio
from playwright.async_api import async_playwright
import requests
from datetime import datetime, timedelta
import json
import pytz
from app.config import Config
from io import BytesIO
from app.digital.kashio.s3_utils import *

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


async def get_token():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, slow_mo=50)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
        )
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        page = await context.new_page()
        token_found = None

        async def handle_request(route):
            nonlocal token_found
            headers = route.request.headers
            if 'authorization' in headers and not token_found:
                token_found = headers['authorization']
            await route.continue_()

        await context.route("**/design.configuration*", handle_request)
        await page.goto("https://kpms.kashio.net/", wait_until='networkidle')

        if "Oops" in await page.content():
            print("xxxxx Error detectado al cargar la pagina KashIO. :( xxxxx")
            await browser.close()
            return None

        await page.fill('input[name="username"], input[type="email"]', Config.USER_NAME_KASHIO)
        await page.fill('input[name="password"]', Config.PASSWORD_KASHIO)
        await page.click('#login-submit-button')

        for _ in range(30):
            if token_found:
                break
            await asyncio.sleep(1)

        await browser.close()
        print(token_found)
        return token_found

def get_data_kashio(token, period='DIA', date_param=None):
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
        end_date = start_date
    
    print(f"--- Descargando transacciones del {start_date} al {end_date} ---")

    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": token
    }

    url = "https://ns10-api-web-extranet.kashio.com.pe/kcms/v1/customers/cus_TZgE7VA6xSxTjmN8eutJcm/invoices"

    current = start_date
    while current <= end_date:
        bloques = [
            (current.replace(hour=5, minute=0, second=0), current.replace(hour=17, minute=0, second=0) - timedelta(seconds=1)),
            (current.replace(hour=17, minute=0, second=0), (current + timedelta(days=1)).replace(hour=5, minute=0, second=0) - timedelta(seconds=1))
        ]

        for i, (from_dt, to_dt) in enumerate(bloques, 1):
            from_date = from_dt.strftime("%Y-%m-%d %H:%M:%S")
            to_date = to_dt.strftime("%Y-%m-%d %H:%M:%S")

            params = {
                "from_date": from_date,
                "to_date": to_date,
                "limit": 100000,
                "start": 0,
                "status": "all"
            }

            print(f"--- Descargando bloque {i} para {current.strftime('%Y-%m-%d')} de {from_date} a {to_date} ---")

            # try:
            #     response = requests.get(url, headers=headers, params=params, timeout=30)
            #     if response.status_code == 200:
            #         s3_key = f"digital/collectors/kashio/input/response_{current.strftime('%Y%m%d_%H%M')}_BLOQUE{i}.json"
            #         upload_file_to_s3(response.content, s3_key)
            #     else:
            #         print(f"xxxx error {response.status_code}: {response.text} xxxx")
            # except Exception as e:
            #     print(f"xxxx Excepcion en bloque {i} del {current.strftime('%Y-%m-%d')}: {e} xxxx")
            max_retries = 5
            for attempt in range(1, max_retries + 1):
                try:
                    response = requests.get(url, headers=headers, params=params, timeout=30)
                    if response.status_code == 200:
                        s3_key = f"digital/collectors/kashio/input/response_{current.strftime('%Y%m%d_%H%M')}_BLOQUE{i}.json"
                        upload_file_to_s3(response.content, s3_key)
                        break  # si descargo con exito salimos del bucle
                    else:
                        print(f"xxxx error {response.status_code}: {response.text} xxxx")
                        # si da error 504 timeout entonces se reintenta
                        if response.status_code == 504 and attempt < max_retries:
                            print(f"Reintentando bloque {i} (intento {attempt}/{max_retries})...")
                            continue
                        else:
                            break  # de ocurrir otro error o culminar los intentos :/
                except Exception as e:
                    print(f"xxxx Excepcion en bloque {i} del {current.strftime('%Y-%m-%d')}: {e} xxxx")
                    if attempt < max_retries:
                        print(f"Reintentando bloque {i} (intento {attempt}/{max_retries})...")
                    else:
                        print(f"Fallo definitivo en bloque {i} tras {max_retries} intentos.")

        current += timedelta(days=1)

def json_excel():
    prefix = "digital/collectors/kashio/input/"
    files = list_files_in_s3(prefix)

    for file_key in files:
        if not file_key.endswith(".json"):
            continue
        
        if "/input/processed/" in file_key:
            continue  

        print(f"**** procesando {file_key}...")
        content = read_file_from_s3(file_key)
        data = json.loads(content.decode("utf-8"))

        if isinstance(data, dict):
            data = data.get("data") or data.get("results") or data.get("invoices") or []

        df = pd.DataFrame(data)
        if df.empty:
            continue

        cols_to_drop = ['creditor', 'ktin', 'livemode', 'metadata', 'object', 'public_id']
        df.drop(columns=[col for col in cols_to_drop if col in df.columns], inplace=True)

        if 'debtor' in df.columns:
            df['debtor_name'] = df['debtor'].apply(lambda d: d.get('name') if isinstance(d, dict) else None)
            df.drop(columns=['debtor'], inplace=True)

        for col in ['late_fee', 'sub_total']:
            if col in df.columns:
                df[col] = df[col].apply(lambda v: v.get('value') if isinstance(v, dict) else None)

        if 'total' in df.columns:
            df['moneda'] = df['total'].apply(lambda v: v.get('currency') if isinstance(v, dict) else None)
            df['total'] = df['total'].apply(lambda v: v.get('value') if isinstance(v, dict) else None)

        if 'status' in df.columns:
            df['status'] = df['status'].replace({
                'PAID': 'Pagado',
                'EXPIRED': 'Expirado'
            })

        df.rename(columns={
            'created': 'FECHA DE CREACIÓN',
            'due_datetime': 'VENCIMIENTO',
            'expiration_datetime': 'EXPIRACIÓN',
            'invoice_id': 'ID ORDEN DE PAGO',
            'name': 'DESCRIPCIÓN',
            'debtor_name': 'NOMBRE CLIENTE',
            'moneda': 'MONEDA',
            'sub_total': 'SUBTOTAL',
            'late_fee': 'MORA',
            'total': 'TOTAL',
            'status': 'ESTADO'
        }, inplace=True)

        fecha_cols = ['FECHA DE CREACIÓN', 'VENCIMIENTO', 'EXPIRACIÓN']
        for col in fecha_cols:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors='coerce') - timedelta(hours=5)
                df[col] = df[col].dt.strftime('%d/%m/%Y %H:%M:%S')

        column_order = [
            'FECHA DE CREACIÓN', 'VENCIMIENTO', 'EXPIRACIÓN', 'ID ORDEN DE PAGO',
            'DESCRIPCIÓN', 'NOMBRE CLIENTE', 'MONEDA', 'SUBTOTAL', 'MORA', 'TOTAL', 'ESTADO'
        ]
        df = df[[col for col in column_order if col in df.columns]]
        
        excel_buffer = BytesIO()
        df.to_excel(excel_buffer, index=False)
        excel_buffer.seek(0)

        # Guardar el .xlsx en input/
        output_key = file_key.replace(".json", ".xlsx")
        upload_file_to_s3(excel_buffer.read(), output_key)

        # Mover el .json a input/processed/ (solo la primera vez)
        processed_key = file_key.replace("input/", "input/processed/", 1)
        upload_file_to_s3(content, processed_key)
        delete_file_from_s3(file_key)

        print(f"#### Procesado: {file_key} -> {output_key} y movido a {processed_key}")

    print("########******* Todos los archivos procesados. *******########")


if __name__ == "__main__":
    token = asyncio.run(get_token())
    if token:
        get_data_kashio(token, period='MES', date_param='072025')
        json_excel()