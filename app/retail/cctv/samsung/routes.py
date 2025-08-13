from app.retail.cctv.samsung.services import extract_data_samsung, service
from fastapi import APIRouter

router = APIRouter()

@router.get("/extract-information-samsung")
def processing_data_samsung():
    result = extract_data_samsung(service)
    if result:
        return {"message": "Informacion extraida con exito para samsung"}
    else:
        return {"message": "Error al conectar al correo o la base de datos en samsung"}