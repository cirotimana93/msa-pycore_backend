from app.retail.DNIcorrelativesRetail.main import get_main

def get_dnicorrelatives_retail():
    try:
        get_main()
        return True
    except Exception as e:
        print(f"ocurrio un error: {e}")
        return False
    
if __name__ == "__main__":
    get_dnicorrelatives_retail()