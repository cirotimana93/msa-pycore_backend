from app.retail.depositosRetirosTlsRetail.main import get_DepositosRetirosTlsRetail
from fastapi import APIRouter

router = APIRouter()
    
    
@router.get("/execute-depositos-retiros-tls-retail")
def execute_similary_mail():
    result = get_DepositosRetirosTlsRetail()
    if result:
        return {"message": "Correo enviado con exito"}
    else:
        return {"message": "Error en el envio"}