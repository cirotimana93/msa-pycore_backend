from app.retail.cctv.hv.services import  extract_data_hv
from fastapi import APIRouter


router = APIRouter()
    
    
@router.get("/extract-information-hv")
def processing_data_hv():
    result = extract_data_hv()
    if result:
        return {"message": "Informacion extraida con exito para hv"}
    else:
        return {"message": "Error al conectar al correo o la base de datos en hv"}
    


