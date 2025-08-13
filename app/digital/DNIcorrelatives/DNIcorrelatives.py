import sys
import os

# # Agregar el directorio raiz del proyecto al PYTHONPATH
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from app.digital.DNIcorrelatives.main import get_main

def get_dnicorrelatives():
    try:
        get_main()
        return True
    except Exception as e:
        print(f"ocurrio un error: {e}")
        return False

if __name__ == "__main__":
    get_dnicorrelatives()