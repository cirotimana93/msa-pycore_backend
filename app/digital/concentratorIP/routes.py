from app.digital.concentratorIP.concentratorIP import get_concentratorip
from fastapi import APIRouter

router = APIRouter()
    
    
@router.get("/execute-concentratorip")
def execute_concentratorip():
    result = get_concentratorip()
    if result:
        return {"message": "Correo enviado con exito"}
    else:
        return {"message": "Error en el envio"}