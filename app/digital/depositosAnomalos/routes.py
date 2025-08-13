from app.digital.depositosAnomalos.depositosAnomalos import get_DepositosAnomalos
from fastapi import APIRouter

router = APIRouter()
    
@router.get("/execute-depositosanomalos")
def execute_DepositosAnomalos():
    result = get_DepositosAnomalos()
    if result:
        return {"message": "Correo enviado con exito"}
    else:
        return {"message": "Error en el envio"}