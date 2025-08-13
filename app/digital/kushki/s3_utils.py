import boto3
from botocore.exceptions import ClientError
import os
from io import BytesIO
from typing import List
from app.config import Config

def get_s3_client_with_role():
    try:
        sts = boto3.client(
            "sts",
            aws_access_key_id=Config.BASE_ACCESS_KEY,
            aws_secret_access_key=Config.BASE_SECRET_KEY
        )
        assumed = sts.assume_role(
            RoleArn=Config.ROLE_ARN,
            RoleSessionName="kashio-session"
        )
        creds = assumed['Credentials']
        return boto3.client(
            "s3",
            region_name=Config.S3_REGION,
            aws_access_key_id=creds['AccessKeyId'],
            aws_secret_access_key=creds['SecretAccessKey'],
            aws_session_token=creds['SessionToken']
        )
    except ClientError as e:
        print("[!] Error al asumir el rol:", e)
        return None

##s3_client = get_s3_client_with_role()

def upload_file_to_s3(content: bytes, s3_key: str):
    try:
        s3_client = get_s3_client_with_role()
        s3_client.put_object(Body=content, Bucket=Config.S3_BUCKET, Key=s3_key)
        print(f"+++ Subido a S3: s3://{Config.S3_BUCKET}/{s3_key} +++")
    except ClientError as e:
        print(f"Error subiendo {s3_key} a S3: {e}")


def read_file_from_s3(s3_key: str) -> bytes:
    try:
        s3_client = get_s3_client_with_role()
        s3 = s3_client
        response = s3.get_object(Bucket=Config.S3_BUCKET, Key=str(s3_key))
        return response['Body'].read()
    except ClientError as e:
        print(f"XXXX error al leer archivo S3: {e} XXXX")
        return b""


def delete_file_from_s3(s3_key: str):
    try:
        s3_client = get_s3_client_with_role()
        s3 = s3_client
        s3.delete_object(Bucket=Config.S3_BUCKET, Key=str(s3_key))
        print(f"***** eliminado de S3: {s3_key} *****")
    except ClientError as e:
        print(f"XXXX error al eliminar archivo de S3: {e} XXXX")


def list_files_in_s3(prefix: str) -> List[str]:
    try:
        s3_client = get_s3_client_with_role()
        s3 = s3_client
        paginator = s3.get_paginator('list_objects_v2')
        pages = paginator.paginate(Bucket=Config.S3_BUCKET, Prefix=prefix)
        files = []
        for page in pages:
            for obj in page.get('Contents', []):
                files.append(obj['Key'])
        return files
    except ClientError as e:
        print(f"XXXX error al listar archivos: {e} XXXX")
        return []


def get_latest_file_from_s3(prefix: str) -> str:
    try:
        files = list_files_in_s3(prefix)
        if not files:
            return None
        # Ordena por fecha (asumiendo que los nombres contienen fechas)
        files.sort(reverse=True)
        return files[0]
    except Exception as e:
        print(f"XXXX error al obtener el archivo mas reciente de S3: {e} XXXX")
        return None
    
    
def get_attachment_from_s3(s3_key):
    # obtiene el contenido binario y el nombre del archivo
    content = read_file_from_s3(s3_key)
    filename = os.path.basename(s3_key)
    return (filename, content)


def download_file_from_s3_to_local(s3_key: str, local_dir: str = "debug_output") -> str:
    try:
        # Crear carpeta local si no existe
        os.makedirs(local_dir, exist_ok=True)

        # Obtener contenido
        content = read_file_from_s3(s3_key)
        if not content:
            print(f"[!] No se pudo descargar {s3_key} desde S3.")
            return None

        # Nombre local
        local_path = os.path.join(local_dir, os.path.basename(s3_key))

        # Guardar localmente
        with open(local_path, "wb") as f:
            f.write(content)

        print(f"[✔] Archivo guardado en local: {os.path.abspath(local_path)}")
        return local_path

    except Exception as e:
        print(f"[!] Error al descargar y guardar archivo de S3: {e}")
        return None