from app.teleservices.concentracionIpRegistros.concentracionIpRegistros import get_ConcentracionIpRegistros
from fastapi import APIRouter

router = APIRouter()
    
@router.get("/execute-concentracionipregistros")
def execute_ConcentracionIpRegistros():
    result = get_ConcentracionIpRegistros()
    if result:
        return {"message": "Correo enviado con exito"}
    else:
        return {"message": "Error en el envio"}