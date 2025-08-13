from datetime import datetime, timedelta
import pytz

def get_query(period='DIA', date_param=None):
    lima_tz = pytz.timezone("America/Lima")
    now = datetime.now(lima_tz)

    if period.upper() == 'MES':
        # si no se paso una fecha usar el mes actual
        if not date_param:
            year = now.year
            month = now.month
        else:
            month = int(date_param[:2])
            year = int(date_param[2:])

        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)

    else:  # 'DIA' por defecto
        if not date_param:
            previous_day = now - timedelta(days=1)
        else:
            ##diasmesaño ddmmyyyy o  ddmmyy
            fmt = '%d%m%Y' if len(date_param) == 8 else '%d%m%y'
            previous_day = datetime.strptime(date_param, fmt)
        start_date = previous_day.replace(hour=0, minute=0, second=0)
        end_date = start_date + timedelta(days=1)

    # convertimos a string en formato compatible con la db
    start_date_sql = start_date.strftime('%Y-%m-%dT%H:%M:%S')
    end_date_sql = end_date.strftime('%Y-%m-%dT%H:%M:%S')
    
    print(f"Query generado para el periodo {period} desde {start_date_sql} hasta {end_date_sql}")

    return f"""
    SELECT 
        CONCAT(t.[db], '.', t.[operation]) as id,
        DATEADD(hour, -5, t.operation_date) as fecha,
        CASE 
            WHEN t.status = 'NEW' THEN 'Nuevo'
            WHEN t.status = 'SUCCESS' THEN 'Válido'
            WHEN t.status = 'LIMIT_EXCEEDED' THEN 'Límites excedidos'
            WHEN t.status = 'DENIED' THEN 'Denegado'
            ELSE t.status  
        END as estado,
        DATEADD(hour, -5, t.updated_date) as fecha_modificacion,
        CONCAT(t.[db], '.', t.[user]) as usuario,
        u.email as email,
        CAST(t.amount/100.0 AS DECIMAL(18,2)) as cantidad,
        t.idempotence as id_externo,
        t.method as metodo,
        t.extra as respuesta,
        u.agent as agente,
        DATEADD(hour, -5, u.created_date) as fecha_registro
    FROM [dbo].[bronze_data_transactions] t
    INNER JOIN [dbo].[bronze_data_users] u ON t.[user] = u.[user]
    WHERE 
        t.method LIKE '%KUSHKI%' AND
        DATEADD(HOUR, -5, t.updated_date) >= '{start_date_sql}' AND
        DATEADD(HOUR, -5, t.updated_date) < '{end_date_sql}'
    ORDER BY t.updated_date ASC
    """
