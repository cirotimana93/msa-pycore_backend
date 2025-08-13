from app.digital.kashio.main import get_main_kashio
from fastapi import APIRouter

router = APIRouter()
    
    
@router.get("/execute-getkashio")
def execute_get_kashio(period: str = 'DIA', date_param: str = None):
    result = get_main_kashio(period, date_param)
    if result:
        return {"message": "Correo  de recaudos kashio enviado con exito"}
    else:
        return {"message": "Error en el envio"}