import os,sys,json
from pathlib import Path
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from playwright.sync_api import sync_playwright
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']);out.mkdir(parents=True,exist_ok=True)
base='https://servis-remstroi.ru'
result={'status':'running','get':None,'invalid_post':None,'real_lead_sent':False}
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome',headless=True)
 context=browser.new_context()
 page=context.new_page()
 page.goto(base+'/uslugi/naruzhnaya-otdelka/obshivka-saydingom/',wait_until='domcontentloaded',timeout=25000)
 getres=page.request.get(base+'/submit-application.php',timeout=20000)
 getbody=getres.text()[:1200]
 result['get']={'status':getres.status,'allow':getres.headers.get('allow'),'message_excerpt':getbody[:500]}
 # Deliberately invalid: required fields are empty. This must return before the mail() branch.
 postres=page.request.post(base+'/submit-application.php',form={'form_type':'service','service_category':'naruzhnaya-otdelka','service_slug':'obshivka-saydingom','name':'','phone':'','agreement':'','details':''},timeout=20000)
 postbody=postres.text()[:1800]
 result['invalid_post']={'status':postres.status,'message_excerpt':postbody[:700],'contains_validation_message':('Укажите имя' in postbody or 'Проверьте заполнение формы' in postbody),'contains_mail_delivery_failure':('Почтовый сервис временно не принял сообщение' in postbody)}
 browser.close()
result['status']='success' if result['get']['status']==405 and result['invalid_post']['status']==422 and result['invalid_post']['contains_validation_message'] and not result['invalid_post']['contains_mail_delivery_failure'] else 'failed'
result['real_lead_sent']=False
(out/'safe-endpoint-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
if result['status']!='success':raise RuntimeError('Endpoint method or validation check unexpected; no valid form submission was sent.')