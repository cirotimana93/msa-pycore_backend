
import sys
import os

# Agregar el directorio raíz del proyecto al PYTHONPATH
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import psycopg
from app.common.mail import send_mail

def test_db_connection():
    try:
        conn = psycopg.connect(
            dbname="",  # Cambia "ts" por el nombre de tu base de datos
            user="",  # Usuario de la base de datos
            password="",  # Contraseña de la base de datos
            host="",  # Dirección del host de la base de datos
            port=1234  # Puerto de la base de datos
        )
        print("Conexión exitosa a la base de datos.")
        conn.close()
    except Exception as e:
        print(f"Error al conectar a la base de datos: {e}")
        
        
asunto = 'Pruebita'
destinatarios = ["ciro.timana@apuestatotal.com"]
mensaje_html = ("<html><body><p>esta es una pruebita</p>"
                "<p>Aqui va el enlace del archivo: <a href='#'>archivito.xlsx</a></p></body></html>")

# if __name__ == "__main__":
#     send_mail(asunto,mensaje_html,destinatarios)    
if __name__ == "__main__":
    test_db_connection()