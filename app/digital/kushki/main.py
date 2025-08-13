from app.digital.kushki.analysis import *

def get_main_kushki(period='DIA', date_param=None):
    try:
        get_data_calimaco(period, date_param)
        process_data_kushki(period, date_param)
        conciliation_data(period, date_param)

        return True
    except Exception as e:
        print(f"Error en get_main: {e}")
        return False
    
if __name__ =="__main__":
    get_main_kushki()