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

###s3_client = get_s3_client_with_role()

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
        s3_client = get_s3_client_with_role()
        s3 = s3_client
        response = s3.list_objects_v2(Bucket=Config.S3_BUCKET, Prefix=prefix)
        if 'Contents' not in response:
            return None

        # Ordenar por la fecha de modificacion
        archivos = sorted(
            response['Contents'],
            key=lambda obj: obj['LastModified'],
            reverse=True  # mas reciente primero
        )

        return archivos[0]['Key']
    except ClientError as e:
        print(f"XXXX error al obtener el archivo mas reciente de S3: {e} XXXX")
        return None
    
def get_attachment_from_s3(s3_key):
    # obtiene el contenido binario y el nombre del archivo
    content = read_file_from_s3(s3_key)
    filename = os.path.basename(s3_key)
    return (filename, content)


def move_file_in_s3(source_key: str, dest_key: str):
    try:
        s3_client = get_s3_client_with_role()
        s3 = s3_client
        copy_source = {'Bucket': Config.S3_BUCKET, 'Key': source_key}
        s3.copy_object(Bucket=Config.S3_BUCKET, CopySource=copy_source, Key=dest_key)
        s3.delete_object(Bucket=Config.S3_BUCKET, Key=source_key)
        print(f"Archivo movido en S3: {source_key} -> {dest_key}")
    except ClientError as e:
        print(f"XXXX error al mover archivo en S3: {e} XXXX")
        
def save_dataframe_to_excel_s3(df, s3_key: str):
    output = BytesIO()
    df.to_excel(output, index=False)
    output.seek(0)
    upload_file_to_s3(output.getvalue(), s3_key)
    print(f"+++ DataFrame guardado en S3 como Excel: {s3_key} +++")