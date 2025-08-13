import sys
import os

# Agregar el directorio raíz del proyecto al PYTHONPATH
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))


from sqlalchemy.engine import URL
from sqlmodel import SQLModel, create_engine, Session
from app.config import Config


url_ts = URL.create(
    drivername="postgresql+psycopg",
    username=Config.DB_USER_TS,
    password=Config.DB_PASSWORD_TS,
    host=Config.DB_HOST_TS,
    port=Config.DB_PORT_TS,
    database=Config.DB_NAME_TS,
)

engine_ts = create_engine(url_ts, echo=True, pool_pre_ping=True)


url_cctv = URL.create(
    drivername="postgresql+psycopg",
    username=Config.DB_USER_CCTV,
    password=Config.DB_PASSWORD_CCTV,
    host=Config.DB_HOST_CCTV,
    port=Config.DB_PORT_CCTV,
    database=Config.DB_NAME_CCTV,
)

engine_cctv = create_engine(url_cctv, echo=True, pool_pre_ping=True)


url_dts = URL.create(
    drivername="postgresql+psycopg",
    username=Config.DB_USER_DTS,
    password=Config.DB_PASSWORD_DTS,
    host=Config.DB_HOST_DTS,
    port=Config.DB_PORT_DTS,
    database=Config.DB_NAME_DTS,
)

engine_dts = create_engine(url_dts, echo=True, pool_pre_ping=True)


url_azure = URL.create(
    drivername="mssql+pyodbc",
    username=Config.AZURE_USERNAME,
    password=Config.AZURE_PASSWORD,
    host=Config.AZURE_SERVER,
    port=1433,
    database=Config.AZURE_DATABASE,
    query={
        "driver": "ODBC Driver 18 for SQL Server",  
        "Encrypt": "yes",
        "TrustServerCertificate": "no",
        "Connection Timeout": "30"
    }
)

engine_azure = create_engine(url_azure, echo=False, pool_pre_ping=True)


def get_ts_session():
    with Session(engine_ts) as session:
        yield session


def get_cctv_session():
    with Session(engine_cctv) as session:
        yield session

def get_dts_session():
    with Session(engine_dts) as session:
        yield session
        
def get_azure_session():
    with Session(engine_azure) as session:
        yield session

def create_all():
    SQLModel.metadata.create_all(bind=engine_cctv)
    SQLModel.metadata.create_all(bind=engine_ts)
    SQLModel.metadata.create_all(bind=engine_dts)
    SQLModel.metadata.create_all(bind=engine_azure)

