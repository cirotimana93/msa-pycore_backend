import pandas as pd
import asyncio
from playwright.async_api import async_playwright
import requests
from datetime import datetime, timedelta
import json
import pytz
from app.config import Config
from io import BytesIO
from app.digital.monnet.s3_utils import *
from app.digital.monnet.get_qr_2mf.use_secret import main as get_validator_main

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

async def get_token_monnet():
    validator = get_validator_main()
    print("token validador es:", validator)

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

        await page.goto("https://payin.monnetpayments.com/pages/auth/login", wait_until="networkidle")

        # Login
        await page.fill('input[name="username"], input[type="email"]', Config.USER_NAME_MONNET)
        await page.fill('input[name="password"]', Config.PASSWORD_MONNET)
        await page.click('button[type="submit"], #kc-login')

        # Esperar a que se cargue el contenido
        await page.wait_for_selector("label", timeout=10000)

        # Buscar el label que contiene el texto 'victor.olivares'
        labels = await page.query_selector_all("label")
        checkbox_found = False

        for label in labels:
            label_text = (await label.inner_text()).strip().lower()
            user = Config.USER_NAME_MONNET
            if user in label_text:
                print(f"[+] Label encontrado para '{user}'")
                await label.click(force=True)
                checkbox_found = True
                print("[+] Label clickeado exitosamente.")
                break

        if not checkbox_found:
            print(f"[!] No se encontro el label para '{user}'.")

        # Esperar inputs OTP
        await page.wait_for_selector('#otp-group input[type="text"]', timeout=10000)
        validator_str = str(validator)
        if len(validator_str) == 6:
            for i, digit in enumerate(validator_str, start=1):
                await page.fill(f'#otp{i}', digit)
            await asyncio.sleep(0.5)
            await page.keyboard.press("Enter")
            print("[+] Codigo OTP ingresado y Enter enviado.")
        else:
            print("[!] Codigo OTP invalido.")
            await browser.close()
            return None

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



def get_data_monnet(token, period='DIA', date_param=None):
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

    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": token
    }

    url = "https://apiin.monnetpayments.com/ms-experience-front/operation-return/api/report/transaction-report?isFilPaymentDate=0"

    from_date = start_date.replace(hour=0, minute=0, second=0).strftime("%Y-%m-%d %H:%M:%S")
    to_date = end_date.replace(hour=0, minute=0, second=0).strftime("%Y-%m-%d %H:%M:%S")

    body = {
        "filters": {
            "startDate": from_date,
            "endDate": to_date,
            "merchantIds": [226],
            "page": 0,
            "size": 1000000,
            "chargeBack": None
        }
    }

    print(f"--- Descargando transacciones del {from_date} al {to_date} ---")

    try:
        response = requests.post(url, headers=headers, json=body, timeout=120) ## subir el timeout para evitar errores 
        if response.status_code == 200:
            file_key = f"digital/collectors/monnet/input/response_{start_date.strftime('%Y%m%d')}.json"
            upload_file_to_s3(response.content, file_key)
            print(f"[✔] Archivo guardado en S3: {file_key}")
        else:
            print(f"[✖] Error {response.status_code}: {response.text}")
    except Exception as e:
        print(f"[✖] Excepción durante descarga: {e}")
        
        
        
        
def json_excel_monnet():
    prefix = "digital/collectors/monnet/input/"
    files = list_files_in_s3(prefix)

    for file_key in files:
        if not file_key.endswith(".json") or "/input/processed/" in file_key:
            continue

        print(f"**** Procesando {file_key}...")
        content = read_file_from_s3(file_key)
        data = json.loads(content.decode("utf-8"))

        data = data.get("data") or data.get("results") or []

        if not data or not isinstance(data, list):
            print("No hay datos validos para procesar.")
            continue

        rows = []
        for item in data:
            row = {
                "Origen": item.get("origin"),
                "Id Operación": item.get("idOperation"),
                "Id Operación Comercio": item.get("merchantOperationNumber"),
                "Código de pago": item.get("paymentCode"),
                "ID procesador": item.get("processorId"),
                "Canal de Pago": item.get("channel"),
                "BANCO": item.get("bankTransfer"),
                "Tipo de Tarjeta": item.get("cardType"),
                "Marca tarjeta": item.get("brand"),
                "Cuotas": 1,
                "Moneda": item.get("currencyAlpha"),
                "Monto": item.get("amount"),
                "Monto Original": item.get("originalAmount"),
                "Estado": item.get("stateDescription"),
                "Info. transacción": "",
                "Fecha/hora de Registro": item.get("registryDate"),
                "Fecha/hora de Pago": item.get("paymentDate"),
                "Fecha de liquidación": item.get("liquidationDate"),
                "Fecha de compensación": item.get("compensationDate"),
                "Fee": item.get("fee"),
                "Impuesto": item.get("tax"),
                "Total Fee & Impuesto": item.get("sumFeeAndTAx"),
                "Nombre Cliente": f"{item.get('customerName', '')} {item.get('customerLastName', '')}".strip(),
                "Id Cliente Comercio": item.get("customerId"),
                "Ret IVA": item.get("ivaWithhold"),
                "Ret Deb&Cred": item.get("debCredWithhold"),
                "Ret Profits": item.get("profitWithhold"),
                "Total Retention": item.get("totalWithholds"),
                "Cash transfer": item.get("otherCharges"),
                "Monto a Liquidar": item.get("netMerchant"),
                "Fecha de Contracargo": item.get("chargeBackDate"),
                "Estado de la alerta": ""
            }
            rows.append(row)

        df = pd.DataFrame(rows)

        # Orden final de columnas
        column_order = [
            "Origen", "Id Operación", "Id Operación Comercio", "Código de pago", "ID procesador", "Canal de Pago",
            "BANCO", "Tipo de Tarjeta", "Marca tarjeta", "Cuotas", "Moneda", "Monto", "Monto Original", "Estado",
            "Info. transacción", "Fecha/hora de Registro", "Fecha/hora de Pago", "Fecha de liquidación",
            "Fecha de compensación", "Fee", "Impuesto", "Total Fee & Impuesto", "Nombre Cliente",
            "Id Cliente Comercio", "Ret IVA", "Ret Deb&Cred", "Ret Profits", "Total Retention",
            "Cash transfer", "Monto a Liquidar", "Fecha de Contracargo", "Estado de la alerta"
        ]
        df = df[column_order]

        # Guardar Excel en memoria
        excel_buffer = BytesIO()
        df.to_excel(excel_buffer, index=False)
        excel_buffer.seek(0)
        
        ## Guardar el .xlsx en input/
        output_key = file_key.replace(".json", ".xlsx")
        upload_file_to_s3(excel_buffer.read(), output_key)
        
        ###solo para pruebas ver lo descargado
        # s3_key = "digital/collectors/monnet/input/response_20250723.xlsx"
        # download_file_from_s3_to_local(s3_key)

        # Mover el .json a input/processed/
        processed_key = file_key.replace("input/", "input/processed/", 1)
        upload_file_to_s3(content, processed_key)
        delete_file_from_s3(file_key)

        print(f"#### Procesado: {file_key} -> {output_key} y movido a {processed_key}")

    print("########******* Todos los archivos procesados. *******########")


# if __name__ == "__main__":
#     asyncio.run(get_token_monnet())

if __name__ == "__main__":
    token = asyncio.run(get_token_monnet())
    # if token:
    #     get_data_monnet(token)
    #     json_excel_monnet()