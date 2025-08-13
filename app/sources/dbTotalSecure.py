import psycopg
import traceback
from app.common.mail import send_mail
from app.config import Config

class dbTotalSecure:
    def __init__(self):
        self.host=Config.DB_HOST_DTS
        self.database=Config.DB_NAME_DTS
        self.user=Config.DB_USER_DTS
        self.password=Config.DB_PASSWORD_DTS
        self.port=Config.DB_PORT_DTS
    
    def __connect(self):
        try:
            return psycopg.connect(
                host=self.host,
                dbname=self.database,
                user=self.user,
                password=self.password,
                port=self.port
            )
        except Exception as e:
            send_mail(f'BOT ERROR', f'Error al conectar con la base de datos "{self.database}". El error es: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
            return None

    def updateData(self, query):
        try:
            connection = self.__connect()
            if not connection:
                raise Exception(f'Error al conectar con la base de datos "{self.database}".')

            try:
                cursor = connection.cursor()
                cursor.execute(query)
                connection.commit()
                return True
            except Exception as e:
                connection.rollback()
                raise e
            finally:
                cursor.close()
                connection.close()

        except Exception as e:
            print(traceback.format_exc())
            send_mail(f'BOT ERROR', f'Error al actualizar en tabla "{query}". El error es : {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])

    def insertData(self, query):
        try:
            connection = self.__connect()
            if not connection:
                raise Exception(f'Error al conectar con la base de datos "{self.database}".')

            try:
                cursor = connection.cursor()
                cursor.execute(query)
                result = cursor.fetchone()
                connection.commit()
                return result[0]
            except Exception as e:
                connection.rollback()
                raise e
            finally:
                cursor.close()
                connection.close()

        except Exception as e:
            send_mail(f'BOT ERROR', f'Error al insertar en tabla "{query}". El error es : {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
            return None