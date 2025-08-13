from app.digital.kushki.main import get_main_kushki
from fastapi import APIRouter

router = APIRouter()
    
    
@router.get("/execute-getkushki")
def execute_get_kushki(period: str = 'DIA', date_param: str = None):
    result = get_main_kushki(period, date_param)
    if result:
        return {"message": "Correo  de recaudos kushki enviado con exito"}
    else:
        return {"message": "Error en el envio"}