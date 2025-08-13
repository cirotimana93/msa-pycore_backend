import os
from dotenv import load_dotenv

class Config:
    load_dotenv()

    APP_ENV = os.getenv("APP_ENV", "development")
    DEBUG = APP_ENV == "development"

    # JWT
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "default_secret_key")
    JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRATION_TIME = int(os.getenv("JWT_EXPIRATION_TIME", 3600))

    # CORS
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "").split(",")

    # CCTV
    DB_USER_CCTV = os.getenv("DB_USER_CCTV", "")
    DB_PASSWORD_CCTV = os.getenv("DB_PASSWORD_CCTV", "")
    DB_HOST_CCTV = os.getenv("DB_HOST_CCTV")
    DB_PORT_CCTV = os.getenv("DB_PORT_CCTV")
    DB_NAME_CCTV = os.getenv("DB_NAME_CCTV")

    # TS
    DB_USER_TS = os.getenv("DB_USER_TS", "")
    DB_PASSWORD_TS = os.getenv("DB_PASSWORD_TS", "")
    DB_HOST_TS = os.getenv("DB_HOST_TS")
    DB_PORT_TS = os.getenv("DB_PORT_TS")
    DB_NAME_TS = os.getenv("DB_NAME_TS")
    
    # ALERTAS
    DB_USER_DTS = os.getenv("DB_USER_DTS", "")
    DB_PASSWORD_DTS = os.getenv("DB_PASSWORD_DTS", "")
    DB_HOST_DTS = os.getenv("DB_HOST_DTS")
    DB_PORT_DTS = os.getenv("DB_PORT_DTS")
    DB_NAME_DTS = os.getenv("DB_NAME_DTS")

    # IMAP CCTV
    IMAP_HOST_CCTV = os.getenv("IMAP_HOST_CCTV")
    IMAP_PORT_CCTV = os.getenv("IMAP_PORT_CCTV")
    IMAP_USER_CCTV = os.getenv("IMAP_USER_CCTV")
    IMAP_PASSWORD_CCTV = os.getenv("IMAP_PASSWORD_CCTV")
    CARPETA_ENTRADA = os.getenv("CARPETA_ENTRADA")
    CARPETA_PROCESADOS = os.getenv("CARPETA_PROCESADOS")

    # IMAP TS
    IMAP_HOST_TS = os.getenv("IMAP_HOST_TS")
    IMAP_PORT_TS = os.getenv("IMAP_PORT_TS")
    IMAP_USER_TS = os.getenv("IMAP_USER_TS")
    IMAP_PASSWORD_TS = os.getenv("IMAP_PASSWORD_TS")
    CARPETA_ENTRADA_TS = os.getenv("CARPETA_ENTRADA_TS")
    CARPETA_PROCESADOS_TS = os.getenv("CARPETA_PROCESADOS_TS")

    # API Key
    API_KEY = os.getenv("API_KEY")
    
    # SMTP GOOGLE
    REMITENTE = os.getenv("REMITENTE")
    SMTP_SERVER = os.getenv("SMTP_SERVER")
    SMTP_PORT = os.getenv("SMTP_PORT")
    SMTP_USER = os.getenv("SMTP_USER")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
    
    # CREDENCIALES AZURE
    
    AZURE_SERVER = os.getenv("AZURE_SERVER")
    AZURE_DATABASE = os.getenv("AZURE_DATABASE")
    AZURE_USERNAME = os.getenv("AZURE_USERNAME")
    AZURE_PASSWORD = os.getenv("AZURE_PASSWORD")

    # CREDENCIALES DATABRICKS
    DATABRICKS_HOST = os.getenv("DATABRICKS_HOST")
    DATABRICKS_PATH = os.getenv("DATABRICKS_PATH")
    DATABRICKS_TOKEN = os.getenv("DATABRICKS_TOKEN")

    # CORREO PARA NOTIFICACIONES
    CORREO_PREVENCION_ONLINE = os.getenv("CORREO_PREVENCION_ONLINE", "")
    CORREO_PREVENCION_TELESERVICIOS = os.getenv("CORREO_PREVENCION_TELESERVICIOS", "")
    CORREO_PREVENCION_RETAIL = os.getenv("CORREO_PREVENCION_RETAIL", "")
    
    CORREO_DNICORRELATIVOS= os.getenv("CORREO_DNICORRELATIVOS", "")
    CORREO_CONCENTRACIONIP= os.getenv("CORREO_CONCENTRACIONIP", "")
    CORREO_DNICORRELATIVOSRETAIL= os.getenv("CORREO_DNICORRELATIVOSRETAIL", "")
    CORREO_SIMILITUEMAILRETAIL= os.getenv("CORREO_SIMILITUEMAILRETAIL", "")
    
    # CREDENCIALES KASHIO
    USER_NAME_KASHIO = os.getenv("USER_NAME_KASHIO", "")
    PASSWORD_KASHIO = os.getenv("PASSWORD_KASHIO", "")
    CORREO_KASHIO = os.getenv("CORREO_KASHIO", "")
    
    # CREDENCIALES MONNET
    USER_NAME_MONNET = os.getenv("USER_NAME_MONNET", "")
    PASSWORD_MONNET = os.getenv("PASSWORD_MONNET", "")
    CORREO_MONNET = os.getenv("CORREO_MONNET", "")
    
    # CREDENCIALES KUSHKI
    USER_NAME_KUSHKI = os.getenv("USER_NAME_KUSHKI", "")
    PASSWORD_KUSHKI = os.getenv("PASSWORD_KUSHKI", "")
    CORREO_KUSHKI = os.getenv("CORREO_KUSHKI", "")

    # s3
    AWS_REGION = os.getenv("AWS_REGION", "")
    AWS_ROLE_ARN = os.getenv("AWS_ROLE_ARN", "")
    AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY", "")
    AWS_SECRET_KEY = os.getenv("AWS_SECRET_KEY", "")
    AWS_BUCKET_NAME = os.getenv("AWS_BUCKET_NAME", "")
    
    # === S3 CONFIGURACION === #
    S3_BUCKET = os.getenv("S3_BUCKET", "")
    S3_BASE_PREFIX = os.getenv("S3_BASE_PREFIX", "")
    S3_REGION = os.getenv("S3_REGION", "")

    # Credenciales permanentes
    BASE_ACCESS_KEY = os.getenv("BASE_ACCESS_KEY", "")
    BASE_SECRET_KEY = os.getenv("BASE_SECRET_KEY", "")
    ROLE_ARN = os.getenv("ROLE_ARN", "")