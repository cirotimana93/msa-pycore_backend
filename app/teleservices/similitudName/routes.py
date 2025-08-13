from app.teleservices.similitudName.similitudName import get_SimilitudName
from fastapi import APIRouter

router = APIRouter()
    
@router.get("/execute-similitudname")
def execute_SimilitudName():
    result = get_SimilitudName()
    if result:
        return {"message": "Correo enviado con exito"}
    else:
        return {"message": "Error en el envio"}