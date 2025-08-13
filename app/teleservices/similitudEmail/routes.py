from app.teleservices.similitudEmail.similitudEmail import get_SimilitudEmail
from fastapi import APIRouter

router = APIRouter()
    
@router.get("/execute-similitudemail")
def execute_SimilitudEmail():
    result = get_SimilitudEmail()
    if result:
        return {"message": "Correo enviado con exito"}
    else:
        return {"message": "Error en el envio"}