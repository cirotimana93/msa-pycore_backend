from fastapi import APIRouter

router = APIRouter()


from .hv.routes import *  # Importar las rutas del sistema CCTV


def init_cctv_routes(app):
    app.include_router(router, prefix="/cctv", tags=["CCTV"])