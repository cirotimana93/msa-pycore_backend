from app.digital.DNIcorrelatives.DNIcorrelatives import get_dnicorrelatives
from fastapi import APIRouter

router = APIRouter()
    
    
@router.get("/execute-dnicorrelatives")
def execute_dnicorrelatives():
    result = get_dnicorrelatives()
    if result:
        return {"message": "Correo enviado con exito"}
    else:
        return {"message": "Error en el envio"}