from app.teleservices.bcp.services import  extract_data_bcp
from fastapi import APIRouter

router = APIRouter()
    
    
@router.get("/extract-information-ts-bcp")
def extract_information_ts_bcp():
    result = extract_data_bcp()
    if result:
        return {"message": "Informacion extraida con exito para bcp"}
    else:
        return {"message": "Error al conectar al correo o la base de datos en bcp"}