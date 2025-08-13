from app.retail.DNIcorrelativesRetail.DNIcorrelativesRetail import get_dnicorrelatives_retail
from fastapi import APIRouter

router = APIRouter()
    
    
@router.get("/execute-dnicorrelativesretail")
def execute_dnicorrelativesretail():
    result = get_dnicorrelatives_retail()
    if result:
        return {"message": "Correo enviado con exito"}
    else:
        return {"message": "Error en el envio"}