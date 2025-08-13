from datetime import datetime
import pytz
from rapidfuzz import fuzz

def group_similar_names(df, umbral=70):
    # filtro inicial
    df = df[
        df["Nombres"].notna() &
        df["Apellidos"].notna() &
        (df["Nombres"] != "") &
        (df["Apellidos"] != "")
    ].copy()

    df["grupo"] = -1
    df["similarity"] = None
    grupo_actual = 0
    usados = set()
    current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d%H%M')

    for idx, row in df.iterrows():
        if idx in usados:
            continue
        nombre_base = f"{row['Nombres']} {row['Apellidos']}".strip().lower()
        grupo_miembros = [(idx, 100)] 
        for idx2, row2 in df.iterrows():
            if idx2 in usados or idx2 == idx:
                continue
            nombre_comp = f"{row2['Nombres']} {row2['Apellidos']}".strip().lower()
            score = fuzz.ratio(nombre_base, nombre_comp)
            if score >= umbral:
                grupo_miembros.append((idx2, score))
        if len(grupo_miembros) > 1:
            for idx_grupo, sim in grupo_miembros:
                df.at[idx_grupo, "grupo"] = grupo_actual
                df.at[idx_grupo, "similarity"] = round(sim, 2)
                usados.add(idx_grupo)
            grupo_actual += 1

    df = df[df["grupo"] != -1].copy()

    # Reasignar CASE_001, CASE_002... ordenados
    grupos_ordenados = {old: new for new, old in enumerate(sorted(df["grupo"].unique()))}
    df["case_number"] = df["grupo"].map(lambda g: f"{current_time}_{grupos_ordenados[g]+1:03d}")

    return df.drop(columns=["grupo"]).sort_values("case_number").reset_index(drop=True)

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