from app.digital.monnet.main import get_main_monnet
from fastapi import APIRouter

router = APIRouter()
    
    
@router.get("/execute-getmonnet")
def execute_get_monnet(period: str = 'DIA', date_param: str = None):
    result = get_main_monnet(period, date_param)
    if result:
        return {"message": "Correo  de recaudos monnet enviado con exito"}
    else:
        return {"message": "Error en el envio"}