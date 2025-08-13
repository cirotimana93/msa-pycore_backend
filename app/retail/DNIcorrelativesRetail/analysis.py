import pandas as pd
from datetime import datetime
import pytz

def find_correlative_dnis(df):
    """encuentra dnis correlativos en los datos"""
    df_dni = df[df['tipo documento'] == 'DNI'].copy()
    df_dni['national_id'] = pd.to_numeric(df_dni['numero documento'], errors='coerce')
    df_dni = df_dni.sort_values(by='national_id').reset_index(drop=True)
    df_dni['difference'] = df_dni['national_id'].diff()

    current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d%H%M')
    df_dni['case_number'] = None
    group_num = 1

    for i in range(1, len(df_dni)):
        if 1 <= df_dni['difference'].iloc[i] <= 10:
            if pd.isna(df_dni.loc[i - 1, 'case_number']):
                df_dni.loc[i - 1, 'case_number'] = f"{current_time}_{group_num}"
            df_dni.loc[i, 'case_number'] = df_dni.loc[i - 1, 'case_number']
        else:
            group_num += 1
            df_dni.loc[i, 'case_number'] = f"{current_time}_{group_num}"

    return df_dni

def filter_and_rename_groups(df_dni):
    """filtra y renombra los grupos de dnis correlativos"""
    group_counts = df_dni['case_number'].value_counts()
    valid_groups = group_counts[group_counts >= 2].index
    df_dni = df_dni[df_dni['case_number'].isin(valid_groups)].copy()

    current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d%H%M')
    df_dni['nuevo_case_number'] = df_dni.groupby('case_number', sort=False).ngroup() + 1
    df_dni['case_number'] = df_dni['nuevo_case_number'].apply(lambda x: f"{current_time}_{x}")
    
    return df_dni.drop(columns=['nuevo_case_number', 'national_id', 'difference'])

def rename_columns(df):
    """renombra las columnas del dataframe"""
    return df.rename(columns={
        "Nombres": "first_name",
        "Apellidos": "last_name",
        "Correo Electronico": "email",
        "tipo documento": "national_id_type",
        "numero documento": "national_id",
        "Fecha Nacimiento": "birthday",
        "fecha registro": "register_date",
        "premio": "prize",
        "monto premio": "prize_amount",
        "fecha pago": "payment_date",
        "cc tienda pago": "payment_cc_id",
        "tienda pago": "payment_store",
        "zona pago": "payment_zone",
        "Numero Celular": "mobile_number",
        "Ip Registro": "register_ip"
    })