from app.retail.flujoCaja.main import get_FlujoCaja
from fastapi import APIRouter

router = APIRouter()
    
@router.get("/flujo-caja")
def execute_flujo_caja():
    result = get_FlujoCaja()
    if result:
        return {"message": "Procesado correctamente"}
    else:
        return {"message": "Error al procesar el flujo de caja"}