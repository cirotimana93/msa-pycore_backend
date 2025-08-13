from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.security.api_key import APIKeyHeader
from contextlib import asynccontextmanager

from app.events import *
from app.config import Config


# CANAL RETAIL
from app.retail.cctv.hv.routes import router as cctv_router
from app.retail.cctv.samsung.routes import router as samsung_router
from app.retail.DNIcorrelativesRetail.routes import router as dnicorrelatives_retail_router
from app.retail.similarymail.routes import router as  similitud_email_router
from app.retail.similaryname.routes import router as similitud_name_router
from app.retail.depositosRetirosTlsRetail.routes import router as depositos_retiros_tls_retail_router
from app.retail.flujoCaja.routes import router as flujo_caja_router

# CANAL DIGITAL
from app.digital.loginIpBlacklist.routes import router as online_login_blacklist_router
from app.digital.depositosAnomalos.routes import router as online_depositos_anomalos_router
from app.digital.similitudEmail.routes import router as online_similitud_email_router
from app.digital.concentratorIP.routes import router as concentratorip_router
from app.digital.DNIcorrelatives.routes import router as dnicorrelatives_router
from app.digital.kashio.routes import router as getkashio_router
from app.digital.monnet.routes import router as getmonnet_router
from app.digital.kushki.routes import router as getkushki_router

# CANAL TELESERVICES
from app.teleservices.similitudEmail.routes import router as tls_similitud_email_router
from app.teleservices.documentosCorrelativos.routes import router as tls_documentos_correlativos_router
from app.teleservices.similitudName.routes import router as tls_similitud_name_router
from app.teleservices.bcp.routes import router as ts_bcp_router
from app.teleservices.interbank.routes import router as ts_ibk_router
from app.teleservices.concentracionIpRegistros.routes import router as tls_concentratoripregistros_router

API_KEY = Config.API_KEY  
API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

def validar_api_key(api_key: str = Depends(api_key_header)):
    if api_key != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No autorizado",
        )

@asynccontextmanager
async def lifespan(app: FastAPI):
    if(Config.DEBUG == False):
        # processing_data_with_cron_hv()
        # processing_data_with_cron_samsung()
        # processing_data_with_cron_bcp()
        # processing_data_with_cron_ibk()
        processing_data_with_cron_concentratorip()
        processing_data_with_cron_dnicorrelatives()
        processing_data_with_cron_correlativesretail()
        processing_data_with_cron_loginipblacklist()
        processing_data_with_cron_depositosanomalos()
        processing_data_with_cron_similitudEmailOnline_09()
        processing_data_with_cron_similitudEmailOnline_16()
        processing_data_with_cron_similitudEmailTls_09()
        processing_data_with_cron_similitudEmailTls_16()
        processing_data_with_cron_documentosCorrelativosTls()
        processing_data_with_cron_similitudNameTls_09()
        processing_data_with_cron_similitudNameTls_16()
        processing_data_with_cron_concentratorIpRegistrosTls()
        processing_data_with_cron_similarymailretail()
        processing_data_with_cron_similarynameretail()
        processing_data_with_cron_getkashio()
        processing_data_with_cron_getmonnet()
        processing_data_with_cron_getkushki()
        processing_data_with_cron_depositosRetirosTlsRetail()
        processing_data_with_cron_getFlujoCaja()
    yield

# Crear una instancia de FastAPI, Swagger y OpenAPI
app = FastAPI(
    title="Backend Project API",
    description="API AT.Pycore",
    lifespan=lifespan
)

# esquema para el boton de autorizacion de swagger
def custom_openapi_schema():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

    openapi_schema["components"]["securitySchemes"] = {
        "APIKeyHeader": {
            "type": "apiKey",
            "in": "header",
            "name": API_KEY_NAME
        }
    }

    for path in openapi_schema["paths"].values():
        for method in path.values():
            method.setdefault("security", []).append({"APIKeyHeader": []})

    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi_schema

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=Config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Conectar routers
## RETAIL
app.include_router(cctv_router, prefix="/retail", tags=["CCTV-HV"], dependencies=[Depends(validar_api_key)])
app.include_router(samsung_router, prefix="/retail", tags=["CCTV-SAMSUNG"], dependencies=[Depends(validar_api_key)])
app.include_router(dnicorrelatives_retail_router, prefix="/retail", tags=["CORRELATIVES-RETAIL"], dependencies=[Depends(validar_api_key)])
app.include_router(similitud_email_router, prefix="/retail", tags=["SIMILARY-EMAILS-RETAIL"], dependencies=[Depends(validar_api_key)])
app.include_router(similitud_name_router, prefix="/retail", tags=["SIMILARY-NAMES"], dependencies=[Depends(validar_api_key)])
app.include_router(depositos_retiros_tls_retail_router, prefix="/retail", tags=["DEPOSITOS-RETIROS-TLS-RETAIL"], dependencies=[Depends(validar_api_key)])
app.include_router(flujo_caja_router, prefix="/retail", tags=["FLUJO-CAJA"], dependencies=[Depends(validar_api_key)])

##DIGITAL
app.include_router(online_login_blacklist_router, prefix="/digital", tags=["LOGIN-IP-BLACKLIST"], dependencies=[Depends(validar_api_key)])   
app.include_router(online_depositos_anomalos_router, prefix="/digital", tags=["DEPOSITOS-ANOMALOS"], dependencies=[Depends(validar_api_key)]) 
app.include_router(online_similitud_email_router, prefix="/digital", tags=["SIMILARY-EMAILS-DIGITAL"], dependencies=[Depends(validar_api_key)]) 
app.include_router(concentratorip_router, prefix="/digital", tags=["CONCENTRATOR-IP"], dependencies=[Depends(validar_api_key)])
app.include_router(dnicorrelatives_router, prefix="/digital", tags=["DNI-CORRELATIVES"], dependencies=[Depends(validar_api_key)])
app.include_router(getkashio_router, prefix="/digital", tags=["CONCILIACION-KASHIO"], dependencies=[Depends(validar_api_key)])
app.include_router(getmonnet_router, prefix="/digital", tags=["CONCILIACION-MONNET"], dependencies=[Depends(validar_api_key)])
app.include_router(getkushki_router, prefix="/digital", tags=["CONCILIACION-KUSHKI"], dependencies=[Depends(validar_api_key)])

##TELESERVICES
app.include_router(ts_bcp_router, prefix="/teleservices", tags=["TS-BCP"], dependencies=[Depends(validar_api_key)])
app.include_router(ts_ibk_router, prefix="/teleservices", tags=["TS-INTERBANK"], dependencies=[Depends(validar_api_key)])
app.include_router(tls_similitud_email_router, prefix="/teleservices", tags=["SIMILARY-EMAILS-TS"], dependencies=[Depends(validar_api_key)]) 
app.include_router(tls_documentos_correlativos_router, prefix="/teleservices", tags=["DOCUMENTOS-CORRELATIVOS"], dependencies=[Depends(validar_api_key)])   
app.include_router(tls_similitud_name_router, prefix="/teleservices", tags=["SIMILITUD-NAME"], dependencies=[Depends(validar_api_key)])   
app.include_router(tls_concentratoripregistros_router, prefix="/teleservices", tags=["CONCENTRATOR-IP"], dependencies=[Depends(validar_api_key)])

# Mensaje de bienvenida
@app.get("/")
def read_root():
    return {"message": "Bienvenido al servicio de Pycore-Backend API"}
