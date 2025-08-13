from app.teleservices.documentosCorrelativos.documentosCorrelativos import get_DocumentosCorrelativos
from fastapi import APIRouter

router = APIRouter()
    
@router.get("/documentos-correlativos-tls")
def execute_SimilitudEmail():
    result = get_DocumentosCorrelativos()
    if result:
        return {"message": "Correo enviado con exito"}
    else:
        return {"message": "Error en el envio"}