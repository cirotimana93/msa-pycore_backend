from app.retail.similaryname.similaryname import get_similary_name
from fastapi import APIRouter

router = APIRouter()
    
    
@router.get("/execute-similitaryname")
def execute_similary_name():
    result = get_similary_name()
    if result:
        return {"message": "Correo enviado con exito"}
    else:
        return {"message": "Error en el envio"}