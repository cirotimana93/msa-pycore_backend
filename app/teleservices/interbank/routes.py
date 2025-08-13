from app.teleservices.interbank.services import  extraer_data_ibk
from fastapi import APIRouter

router = APIRouter()
    
    
@router.get("/extract-information-ts-ibk")
def extract_information_ts_ibk():
    result = extraer_data_ibk()
    if result:
        return {"message": "Informacion extraida con exito para interbank"}
    else:
        return {"message": "Error al conectar al correo o la base de datos en interbank"}