import os
import glob
import pandas as pd
from datetime import datetime
import pytz

def get_latest_retail_file(folder_path):
    """obtiene el archivo mas reciente de clientes retail"""
    pattern = os.path.join(folder_path, "Nuevos Clientes Retail*.xlsx")
    files = glob.glob(pattern)
    
    if not files:
        raise FileNotFoundError("no se encontro ningun archivo 'Nuevos Clientes Retail*.xlsx'")
    
    return max(files, key=os.path.getmtime)

def read_retail_data(file_path):
    """lee y procesa los datos del archivo retail"""
    df = pd.read_excel(file_path, dtype={"numero documento": str})
    return df

def save_results_to_excel(df, output_dir, filename_prefix):
    """guarda los resultados en un archivo excel"""
    current_time = datetime.now(pytz.timezone("America/Lima")).strftime('%Y%m%d%H%M')
    output_path = os.path.join(output_dir, f'{filename_prefix}_{current_time}.xlsx')
    df.to_excel(output_path, index=False)
    return output_path