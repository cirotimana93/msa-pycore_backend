import traceback
import requests
import pandas as pd
from io import StringIO
from app.common.mail import send_mail

class dsGoogleSheet:

    def __init__(self, idGoogleSheet):
        self.idGoogleSheet = idGoogleSheet

    # Conexion a google sheet IP BlackList
    def getData(self):
        try:
            url = f'https://docs.google.com/spreadsheets/d/{self.idGoogleSheet}/gviz/tq?tqx=out:csv'
            response = requests.get(url, verify=False)  # <--- Ignora verificación SSL (peligroso)
            df = pd.read_csv(StringIO(response.text))
            return df
        except Exception as e:
            send_mail('ERROR GOOGLE SHEET',  f'Error al conectar con google sheet {self.idGoogleSheet} el error es: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
            return None