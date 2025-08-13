from fastapi_utilities import repeat_at

# CANAL RETAIL
from app.retail.cctv.hv.services import extract_data_hv
from app.retail.cctv.samsung.services import extract_data_samsung, service
from app.retail.DNIcorrelativesRetail.DNIcorrelativesRetail import get_dnicorrelatives_retail
from app.retail.similarymail.similarymail import get_similary_mail
from app.retail.similaryname.similaryname import get_similary_name
from app.retail.depositosRetirosTlsRetail.main import get_DepositosRetirosTlsRetail
from app.retail.flujoCaja.main import get_FlujoCaja

# CANAL DIGITAL
from app.digital.loginIpBlacklist.loginBlackList import get_LoginIpBlacklist as get_LoginIpBlacklistOnline
from app.digital.depositosAnomalos.depositosAnomalos import get_DepositosAnomalos as get_DepositosAnomalosOnline
from app.digital.similitudEmail.similitudEmail import get_SimilitudEmail as get_SimilitudEmailOnline
from app.digital.concentratorIP.concentratorIP import get_concentratorip
from app.digital.DNIcorrelatives.DNIcorrelatives import get_dnicorrelatives
from app.digital.kashio.main import get_main_kashio
from app.digital.monnet.main import get_main_monnet
from app.digital.kushki.main import get_main_kushki

# CANAL TELESERVICES
from app.teleservices.similitudEmail.similitudEmail import get_SimilitudEmail as get_SimilitudEmailTls
from app.teleservices.documentosCorrelativos.documentosCorrelativos import get_DocumentosCorrelativos as get_DocumentosCorrelativosTls
from app.teleservices.similitudName.similitudName import get_SimilitudName as get_SimilitudNameTls
from app.teleservices.bcp.services import extract_data_bcp
from app.teleservices.interbank.services import extraer_data_ibk
from app.teleservices.concentracionIpRegistros.concentracionIpRegistros import get_ConcentracionIpRegistros as get_ConcentratorIpRegistrosTls

##   CRON RETAIL   ##

##se procesara cada hora al minuto 1
@repeat_at(cron="1 * * * *")
def processing_data_with_cron_hv():
    print("Extrayendo data hv...")
    extract_data_hv()

##se procesara cada hora al minuto 2
@repeat_at(cron="2 * * * *")
def processing_data_with_cron_samsung():
    print("Extrayendo data samsung...")
    extract_data_samsung(service)

##a las 9:00 am todos los dias   ##+6 or servidor windows
@repeat_at(cron="0 9 * * *")
def processing_data_with_cron_correlativesretail():
    print("Ejecutando correlativos retail...")
    get_dnicorrelatives_retail()
    
##a las 9:01 am todos los dias   ##+6 or servidor windows
@repeat_at(cron="1 9 * * *")
def processing_data_with_cron_similarymailretail():
    print("Ejecutando similitd en correos retail...")
    get_similary_mail()
    
##a las 9:02 am todos los dias   ##+6 or servidor windows
@repeat_at(cron="2 9 * * *")
def processing_data_with_cron_similarynameretail():
    print("Ejecutando similitud en nombres retail...")
    get_similary_name()

@repeat_at(cron="1 * * * *")
def processing_data_with_cron_depositosRetirosTlsRetail():
    print("Ejecutando depositos retiros tls retail...")
    get_DepositosRetirosTlsRetail()

@repeat_at(cron="0 9 * * *")
def processing_data_with_cron_getFlujoCaja():
    print("Ejecutando flujo de caja...")
    get_FlujoCaja()

##   CRON DIGITAL   ##  

##se procesara cada hora al minuto 6   
@repeat_at(cron="*/10 * * * *")
def processing_data_with_cron_loginipblacklist():
    print("Ejecutando login ip blacklist...")
    get_LoginIpBlacklistOnline()
    
@repeat_at(cron="*/10 * * * *")
def processing_data_with_cron_depositosanomalos():
    print("Ejecutando depositos anómalos online...")
    get_DepositosAnomalosOnline()

@repeat_at(cron="0 9 * * *")
def processing_data_with_cron_similitudEmailOnline_09():
    print("Ejecutando similitud email online...")
    get_SimilitudEmailOnline()
    
@repeat_at(cron="0 16 * * *")
def processing_data_with_cron_similitudEmailOnline_16():
    print("Ejecutando similitud email online...")
    get_SimilitudEmailOnline()
    
##se procesara cada hora al minuto 5   
@repeat_at(cron="5 * * * *")
def processing_data_with_cron_concentratorip():
    print("Ejecutando concentracion de ips...")
    get_concentratorip()

##se procesara cada hora al minuto 6   
@repeat_at(cron="6 * * * *")
def processing_data_with_cron_dnicorrelatives():
    print("Ejecutando dni correlativos...")
    get_dnicorrelatives()
    
##todos los dias a las 08:30
@repeat_at(cron="30 8 * * *")
def processing_data_with_cron_getkashio():
    print("Ejecutando conciliacion para kashio...")
    get_main_kashio()

##todos los dias a las 07:30
@repeat_at(cron="30 7 * * *")
def processing_data_with_cron_getmonnet():
    print("Ejecutando conciliacion para monnet...")
    get_main_monnet()
    
##todos los dias a las 08:00
@repeat_at(cron="0 8 * * *")
def processing_data_with_cron_getkushki():
    print("Ejecutando conciliacion para kushki...")
    get_main_kushki()


##   CRON TELESERVICES   ##
 
##se procesara cada hora al minuto 3   
@repeat_at(cron="3 * * * *")
def processing_data_with_cron_bcp():
    print("Extrayendo data bcp...")
    extract_data_bcp()
 
##se procesara cada hora al minuto 4    
@repeat_at(cron="4 * * * *")
def processing_data_with_cron_ibk():
    print("Extrayendo data ibk...")
    extraer_data_ibk()
    
@repeat_at(cron="0 15 * * *")
def processing_data_with_cron_similitudEmailTls_09():
    print("Ejecutando similitud email teleservicios...")
    get_SimilitudEmailTls()
    
@repeat_at(cron="0 22 * * *")
def processing_data_with_cron_similitudEmailTls_16():
    print("Ejecutando similitud email teleservicios...")
    get_SimilitudEmailTls()
 
@repeat_at(cron="0 9 * * *")
def processing_data_with_cron_documentosCorrelativosTls():
    print("Ejecutando correlativos teleservicios...")
    get_DocumentosCorrelativosTls()

@repeat_at(cron="0 9 * * *")
def processing_data_with_cron_similitudNameTls_09():
    print("Ejecutando similitud name teleservicios...")
    get_SimilitudNameTls()
    
@repeat_at(cron="0 16 * * *")
def processing_data_with_cron_similitudNameTls_16():
    print("Ejecutando similitud name teleservicios...")
    get_SimilitudNameTls()

@repeat_at(cron="0 9 * * *")
def processing_data_with_cron_concentratorIpRegistrosTls():
    print("Ejecutando concentracion de ip registros teleservicios...")
    get_ConcentratorIpRegistrosTls()