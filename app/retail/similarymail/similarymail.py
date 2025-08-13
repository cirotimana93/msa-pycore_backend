from app.retail.similarymail.main import get_main

def get_similary_mail():
    try:
        get_main()
        return True
    except Exception as e:
        print(f"ocurrio un error: {e}")
        return False
    
if __name__ == "__main__":
    get_similary_mail()