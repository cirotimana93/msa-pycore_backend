import pyodbc
import traceback
import pandas as pd

from app.config import Config
from app.common.mail import send_mail

class dbCalimaco:

    def __init__(self):

        server = Config.AZURE_SERVER
        database = Config.AZURE_DATABASE
        username = Config.AZURE_USERNAME
        password = Config.AZURE_PASSWORD
        driver = '{ODBC Driver 18 for SQL Server}'
        trustCert = 'yes'

        self.__cadenaConexion = 'DRIVER='+driver+';SERVER='+server+';DATABASE='+database+';UID='+username+';PWD='+ password+';TrustServerCertificate='+trustCert
        
    def __connect(self):
        try:
            return pyodbc.connect(self.__cadenaConexion)
        except Exception as e:
            send_mail(f'BOT ERROR', f'Error al conectar con la base de datos "{self.database}". El error es: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
            return None

    def getLastLogin(self, fecha_inicio=None):
        cnxn = self.__connect()
        cursor = cnxn.cursor()
        rows = None

        condition = ""
        if fecha_inicio:
            condition = f" DATEADD(HOUR, -5, UL.login_date) > '{fecha_inicio}' "
        else:
            condition = " UL.login_date > DATEADD(HOUR, -1, GETDATE()) "

        try:
            query = f"""SELECT
                        UL.[user]
                        ,U.first_name
                        ,U.last_name
                        ,U.email
                        ,U.national_id_type
                        ,U.national_id
                        ,U.birthday
                        ,DATEADD(HOUR, -5, U.[created_date]) AS register_date
                        ,UL.ip
                        ,DATEADD(HOUR, -5, UL.login_date) AS login_date
                        ,U.regulatory_status
                        FROM
                        [dbo].[bronze_auth_users_logins] AS UL 
                        INNER JOIN
                        [dbo].[bronze_data_users] AS U ON U.[user] = UL.[user]
                        WHERE 
                        {condition}
                        ORDER BY
                        UL.login_date DESC"""

            cursor.execute(query)
            rows = cursor.fetchall()
        
        except Exception as e:
            send_mail(f'BOT ERROR', f'Consulta BD Last Logins: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
            return None
        finally:
            cursor.close()
            cnxn.close()
            return rows
    
    def getLastIncomes(self):
        cnxn = self.__connect()
        data = None

        try:
            query = """
                    WITH FilteredTransactions AS (
                        SELECT
                            T.[user],
                            T.[amount] / 100 AS amount,
                            T.[method],
                            T.[type],
                            T.[status],
                            DATEADD(HOUR, -5, T.[updated_date]) AS updated_date
                        FROM [dbo].[bronze_data_transactions] T
                        WHERE 
                            T.[type] = 'DEPOSIT'
                            AND T.[status] = 'SUCCESS'
                            AND T.[amount] / 100 >= 1000
                            AND T.[method] != 'ATPAYMENTTELESERVICIOS' -- Excluir este método
                            AND T.[updated_date] > DATEADD(DAY, -1, GETDATE()) -- Últimas 24 Horas
                    )
                    SELECT
                        U.[user], 
                        (CAST(U.db AS VARCHAR(3)) + '.' + CAST(U.[user] AS VARCHAR(20))) AS Idplayer,
                        CONCAT(U.[last_name], ', ', U.[first_name]) AS "Nombres y Apellidos",  
                        DATEADD(HOUR, -5, U.[created_date]) AS register_date,
                        FT.amount,
                        FT.[method],
                        FT.[type],
                        FT.[status],
                        FT.updated_date,
                        U.first_name,
                        U.last_name,
                        U.email,
                        U.national_id_type,
                        U.national_id,
                        U.birthday
                    FROM FilteredTransactions FT
                    JOIN [dbo].[bronze_data_users] U ON FT.[user] = U.[user];
                    """

            data = pd.read_sql(query, cnxn)
        
        except Exception as e:
            send_mail(f'BOT ERROR', f'Consulta BD Last Despositos: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
            return None
        finally:
            cnxn.close()
            return data
    
    def getUsuariosMail(self):
        cnxn = self.__connect()
        data = None

        try:
            query = """
                WITH usuarios AS (
                    SELECT 
                        a.[user], 
                        a.[first_name], 
                        a.[last_name],
                        (a.[first_name] + ' ' + a.[last_name]) AS full_name,
                        a.national_id_type,
                        a.[national_id], 
                        DATEADD(HOUR, -5, a.[created_date]) AS register_date, 
                        a.[birthday], 
                        a.[email],
                        a.[regulatory_status],
                        CASE 
                            WHEN EXISTS (
                                SELECT 1
                                FROM [dbo].[bronze_data_transactions] b
                                WHERE b.[user] = a.[user]
                                AND b.[type] = 'DEPOSIT'
                                AND b.[status] = 'SUCCESS'
                                AND DATEADD(HOUR, -5, b.[updated_date]) > DATEADD(DAY, -30, GETDATE())
                            )
                            THEN 'DEPOSITÓ'
                            ELSE 'NO DEPOSITÓ'
                        END AS realizo_deposito
                    FROM [dbo].[bronze_data_users] a
                    WHERE a.[regulatory_status] IN ('ABIERTO')
                    AND a.[company] = 'ATP'
                    AND DATEADD(HOUR, -5, a.[created_date]) > DATEADD(DAY, -3, GETDATE())
                    AND a.[email] IS NOT NULL AND a.[email] <> ''
                )
                SELECT * FROM usuarios;
                """

            data = pd.read_sql(query, cnxn)
        
        except Exception as e:
            send_mail(f'BOT ERROR', f'Consulta BD Correos Ult 72H: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
            return None
        finally:
            cnxn.close()
            return data