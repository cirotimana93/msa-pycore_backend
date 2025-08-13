from app.retail.similarymail.similarymail import get_similary_mail
from fastapi import APIRouter

router = APIRouter()
    
    
@router.get("/execute-similitarymail")
def execute_similary_mail():
    result = get_similary_mail()
    if result:
        return {"message": "Correo enviado con exito"}
    else:
        return {"message": "Error en el envio"}