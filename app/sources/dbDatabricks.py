import traceback
import pandas as pd
from databricks import sql
from app.common.mail import send_mail
from app.config import Config

class dbDatabricks:
    def __connect(self):
        try:
            return sql.connect(server_hostname = Config.DATABRICKS_HOST,
                         http_path       = Config.DATABRICKS_PATH,
                         access_token    = Config.DATABRICKS_TOKEN)
        
        except Exception as e:
            send_mail(f'BOT ERROR', f'Error al conectar con DATABRICKS: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
            return None
    
    def getMvtClientWhitMailLast30Days(self):
        conn = self.__connect()
        if not conn:
            return None
        
        query = """
        SELECT
            c.id AS user
            ,concat(coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.apellido_paterno),''),' ',coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.apellido_materno),'')) AS last_name
            ,coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.nombre),'') AS first_name
            ,concat(coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.nombre),''),' ',coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.apellido_paterno),''),' ',coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.apellido_materno),'')) AS full_name
            ,CASE c.tipo_doc
                WHEN 0 THEN 'DNI'
                WHEN 1 THEN 'CE'
                WHEN 2 THEN 'PASAPORTE'
                WHEN 3 THEN 'PTP'
            END AS national_id_type
            ,c.num_doc AS national_id
            ,c.direccion_ip
            ,c.created_at AS register_date
            ,c.correo AS email
            ,c.fec_nac AS birthday
        FROM
            dlh_apuesta_total.db_bronze.at_mvt_client_cliente c
        WHERE
            c.created_at > date_sub(now(), 30)
            AND
            c.correo is NOT NULL
            AND
            upper(c.correo) not like '%@NO-USER.AT';
        """
        
        try:
            with conn.cursor() as cursor:
                cursor.execute(query)
                result = cursor.fetchall()
                return pd.DataFrame(result, columns=[desc[0] for desc in cursor.description])
        except Exception as e:
            send_mail(f'BOT ERROR', f'Error al obtener datos de mvt_client: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
            return None
    
    def getMvtClientLast30Days(self):
        conn = self.__connect()
        if not conn:
            return None
        
        query = """
        SELECT
            c.id AS user
            ,concat(coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.apellido_paterno),''),' ',coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.apellido_materno),'')) AS last_name
            ,coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.nombre),'') AS first_name
            ,concat(coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.nombre),''),' ',coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.apellido_paterno),''),' ',coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.apellido_materno),'')) AS full_name
            ,CASE c.tipo_doc
                WHEN 0 THEN 'DNI'
                WHEN 1 THEN 'CE'
                WHEN 2 THEN 'PASAPORTE'
                WHEN 3 THEN 'PTP'
            END AS national_id_type
            ,c.num_doc AS national_id
            ,c.direccion_ip
            ,c.created_at AS register_date
            ,c.correo AS email
            ,c.fec_nac AS birthday
        FROM
            dlh_apuesta_total.db_bronze.at_mvt_client_cliente c
        WHERE
            c.created_at > date_sub(now(), 30);
        """
        
        try:
            with conn.cursor() as cursor:
                cursor.execute(query)
                result = cursor.fetchall()
                return pd.DataFrame(result, columns=[desc[0] for desc in cursor.description])
        except Exception as e:
            send_mail(f'BOT ERROR', f'Error al obtener datos de getMvtClientWhitMailLast30Days: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
            return None

    def getCorrelativosLast72H(self):
        conn = self.__connect()
        if not conn:
            return None
        
        query_view = """
        CREATE OR REPLACE TEMP VIEW Correlativos_72H AS
        SELECT
            c.id
            ,c.num_doc
            ,(COUNT(CC.id)+1) AS correlativos
        FROM
            dlh_apuesta_total.db_bronze.at_mvt_client_cliente c
            INNER JOIN
            dlh_apuesta_total.db_bronze.at_mvt_client_cliente cc 
                ON 
                cc.tipo_doc = c.tipo_doc 
                AND 
                try_cast(CC.num_doc AS int) IS NOT NULL 
                AND
                try_cast(CC.num_doc AS int) BETWEEN (try_cast(c.num_doc AS int)-5) AND (try_cast(c.num_doc AS int)+5)
                AND
                cc.id <> c.id
        WHERE
            c.created_at > date_sub(now(), 3)
        AND 
            try_cast(c.num_doc AS int) IS NOT NULL
        GROUP BY
            c.id
            ,c.num_doc
        HAVING
            (COUNT(CC.id)+1) >= 3;
        """

        query_select = """
        SELECT DISTINCT
            c.id
            ,td.descripcion
            ,c.num_doc
            ,c.created_at
        FROM
            Correlativos_72H c72
            INNER JOIN
            dlh_apuesta_total.db_bronze.at_mvt_client_cliente c ON try_cast(c.num_doc AS int) BETWEEN (try_cast(c72.num_doc AS int)-5) AND (try_cast(c72.num_doc AS int)+5)
            INNER JOIN
            dlh_apuesta_total.db_bronze.at_mvt_catalog_tipo_documento td on td.id = c.tipo_doc
        ORDER BY
            c.num_doc ASC;
        """
        
        try:
            with conn.cursor() as cursor:
                cursor.execute(query_view)
                cursor.execute(query_select)
                result = cursor.fetchall()
                return pd.DataFrame(result, columns=[desc[0] for desc in cursor.description])
        except Exception as e:
            send_mail(f'BOT ERROR', f'Error al obtener datos de getCorrelativosLast72H: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
            return None
    
    def getMvtClientIpConcentracion(self):
        conn = self.__connect()
        if not conn:
            return None
        
        query = """
        SELECT
            c.id AS user
            ,concat(coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.apellido_paterno),''),' ',coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.apellido_materno),'')) AS last_name
            ,coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.nombre),'') AS first_name
            ,concat(coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.nombre),''),' ',coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.apellido_paterno),''),' ',coalesce(dlh_apuesta_total.db_parameters.udf_decrypt(c.apellido_materno),'')) AS full_name
            ,CASE c.tipo_doc
                WHEN 0 THEN 'DNI'
                WHEN 1 THEN 'CE'
                WHEN 2 THEN 'PASAPORTE'
                WHEN 3 THEN 'PTP'
            END AS national_id_type
            ,c.num_doc AS national_id
            ,c.created_at AS register_date
            ,c.correo AS email
            ,c.fec_nac AS birthday
            ,c.direccion_ip
            ,ip.total_records
        FROM
            (
                SELECT DISTINCT
                    c.direccion_ip
                    ,COUNT(*) total_records
                FROM
                    dlh_apuesta_total.db_bronze.at_mvt_client_cliente c
                WHERE
                    c.direccion_ip IS NOT NULL
                GROUP BY
                    c.direccion_ip
                HAVING
                    COUNT(c.id) >= 3 
            ) AS ip
            INNER JOIN
            dlh_apuesta_total.db_bronze.at_mvt_client_cliente c ON c.direccion_ip = ip.direccion_ip
        WHERE
            c.created_at >= date_sub(now(), 1)
        ORDER BY
            c.direccion_ip ASC,
            c.created_at ASC;
        """
        
        try:
            with conn.cursor() as cursor:
                cursor.execute(query)
                result = cursor.fetchall()
                return pd.DataFrame(result, columns=[desc[0] for desc in cursor.description])
        except Exception as e:
            send_mail(f'BOT ERROR', f'Error al obtener datos de getMvtClientIpConcentracion: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
            return None
    
    def getDepositosRetirosRetailTlsRetai(self):
        conn = self.__connect()
        if not conn:
            return None
        
        query = """
        SELECT 
            tt.id,
            tt.created_at registro,    
            z.nombre zona, 
            tt.tipo_id cod_tipo,
            CASE
                WHEN tt.tipo_id = 1 THEN 'Deposito'
                WHEN tt.tipo_id = 2 THEN 'Retiro'
                ELSE ''
                END tipo,
            tt.monto monto, 
            tt.client_tipo_doc tipo_doc,
            CONCAT(
                dlh_apuesta_total.db_parameters.udf_decrypt(client_num_doc), 
                ' - ',
                dlh_apuesta_total.db_parameters.udf_decrypt(client_name)
                ) cliente,
            tt.user_id cod_cajero,
            u.usuario cajero,
            l.id cod_local,
            CONCAT('[', l.cc_id, '] ', l.nombre) local,
            tt.txn_id cod_txn,
            tt.status cod_estado,
            CASE
                WHEN tt.status = 1 THEN 'Completado'
                WHEN tt.status = 2 THEN 'Anulado'
                ELSE ''
                END estado
        FROM
            dlh_apuesta_total.db_bronze.at_gestion_tbl_saldo_teleservicios_transaccion tt
            INNER JOIN
            dlh_apuesta_total.db_bronze.at_gestion_tbl_locales l ON tt.cc_id = l.cc_id 
            INNER JOIN
            dlh_apuesta_total.db_bronze.at_gestion_tbl_zonas z ON l.zona_id = z.id
            INNER JOIN
            dlh_apuesta_total.db_bronze.at_gestion_tbl_usuarios u ON tt.user_id = u.id 
        WHERE
            CAST(tt.created_at AS DATE) = CAST(FROM_UTC_TIMESTAMP(now(), 'America/Lima') AS DATE) 
            AND 
            tt.tipo_id = '1'
            AND
            tt.monto >= 1000
        ORDER BY
            tt.id ASC;
        """
        
        try:
            with conn.cursor() as cursor:
                cursor.execute(query)
                result = cursor.fetchall()
                return pd.DataFrame(result, columns=[desc[0] for desc in cursor.description])
        except Exception as e:
            send_mail(f'BOT ERROR', f'Error al obtener datos de getDepositosRetirosRetailTlsRetai: {traceback.format_exc()}', ['mario.robles@apuestatotal.com'])
            return None