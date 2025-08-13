from app.digital.loginIpBlacklist.loginBlackList import get_LoginIpBlacklist
from fastapi import APIRouter

router = APIRouter()
    
@router.get("/execute-loginipblacklist")
def execute_LoginIpBlacklist():
    result = get_LoginIpBlacklist()
    if result:
        return {"message": "Correo enviado con exito"}
    else:
        return {"message": "Error en el envio"}