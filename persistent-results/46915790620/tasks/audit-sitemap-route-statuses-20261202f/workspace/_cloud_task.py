import os,sys,json
from pathlib import Path
from playwright.sync_api import sync_playwright
SITE="https://servis-remstroi.ru"
ROUTES=["/","/kontakty/","/nashi-raboty/","/otzyvy/","/privacy/","/uslugi/","/uslugi/fundamentnye-raboty/","/uslugi/fundamentnye-raboty/gidroizolyatsiya-fundamenta/","/uslugi/fundamentnye-raboty/lentochnye-fundamenty/","/uslugi/fundamentnye-raboty/monolitnye-osnovaniya/","/uslugi/fundamentnye-raboty/otmostka-vokrug-doma/","/uslugi/fundamentnye-raboty/remont-staryh-fundamentov/","/uslugi/fundamentnye-raboty/usilenie-i-ukreplenie/","/uslugi/fundamentnye-raboty/uteplenie-tsokolya/","/uslugi/fundamentnye-raboty/zalivka-fundamentov/","/uslugi/krovelnye-raboty/","/uslugi/krovelnye-raboty/metallocherepitsa-i-profnastil/","/uslugi/krovelnye-raboty/montazh-krovli-s-nulya/","/uslugi/krovelnye-raboty/montazh-myagkoy-krovli/","/uslugi/krovelnye-raboty/polnaya-zamena-krovli/","/uslugi/krovelnye-raboty/remont-protechek/","/uslugi/krovelnye-raboty/remont-stropilnoy-sistemy/","/uslugi/krovelnye-raboty/uteplenie-i-gidroizolyatsiya-kryshi/","/uslugi/krovelnye-raboty/vodostoki-i-krovelnye-elementy/","/uslugi/naruzhnaya-otdelka/","/uslugi/naruzhnaya-otdelka/kompleksnaya-otdelka-fasada/","/uslugi/naruzhnaya-otdelka/obnovlenie-vneshnego-vida-doma/","/uslugi/naruzhnaya-otdelka/obshivka-saydingom/","/uslugi/naruzhnaya-otdelka/otdelka-blok-hausom-i-derevom/","/uslugi/naruzhnaya-otdelka/otdelka-tsokolya/","/uslugi/naruzhnaya-otdelka/pokraska-i-zaschita-dereva/","/uslugi/naruzhnaya-otdelka/remont-i-vosstanovlenie-fasada/","/uslugi/naruzhnaya-otделка/uteplenie-fasada/","/uslugi/pristroiki-i-dop-raboty/","/uslugi/pristroiki-i-dop-raboty/betonnye-raboty/","/uslugi/pristroiki-i-dop-raboty/naruzhnye-lestnitsy/","/uslugi/pristroiki-i-dop-raboty/navesy/","/uslugi/pristroiki-i-dop-raboty/podgotovka-osnovaniya/","/uslugi/pristroiki-i-dop-raboty/remont-kryltsa-i-vhodnoy-gruppy/","/uslugi/pristroiki-i-dop-raboty/stroitelstvo-pristroek/","/uslugi/pristroiki-i-dop-raboty/terrasy-i-verandy/","/uslugi/remont-i-rekonstrukciya/","/uslugi/remont-i-rekonstrukciya/kapitalnyy-remont/","/uslugi/remont-i-rekonstrukciya/kompleksnyy-remont-domov/","/uslugi/remont-i-rekonstrukciya/rekonstruktsiya-zdaniy/","/uslugi/remont-i-rekonstrukciya/remont-derevyannyh-domov/","/uslugi/remont-i-rekonstrukciya/remont-otdelnyh-pomescheniy/","/uslugi/remont-i-rekonstrukciya/remont-pristroek/","/uslugi/remont-i-rekonstrukciya/vosstanovlenie-konstruktsiy/","/uslugi/remont-i-rekonstrukciya/zamena-povrezhdyonnyh-elementov/","/uslugi/vnutrennyaya-отделка/","/uslugi/vnutrennyaya-otdelka/chernovaya-i-chistovaya-otdelka/","/uslugi/vnutrennyaya-otdelka/montazh-gipsokartona/","/uslugi/vnutrennyaya-otdelka/otdelka-panelyami-i-derevom/","/uslugi/vnutrennyaya-otdelka/otdelka-potolkov/","/uslugi/vnutrennyaya-otdelka/pokraska-sten-i-potolkov/","/uslugi/vnutrennyaya-otdelka/shtukaturka-i-shpaklyovka/","/uslugi/vnutrennyaya-otdelka/ukladka-laminata-i-napolnyh-pokrytiy/","/uslugi/vnutrennyaya-otdelka/ukladka-plitki/","/video-otzyvy/"]
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
report={"routes_total":len(ROUTES),"routes_unique":len(set(ROUTES)),"status_map":{},"errors":[]}
with sync_playwright() as p:
    req=p.request.new_context(timeout=30000)
    for route in ROUTES:
        try:
            r=req.get(SITE+route)
            report["status_map"][route]=r.status
            if r.status != 200: report["errors"].append({"route":route,"status":r.status,"final_url":r.url})
        except Exception as e:
            report["status_map"][route]=None
            report["errors"].append({"route":route,"error":type(e).__name__,"detail":str(e)[:300]})
    req.dispose()
report["status"]="success"
(out/"sitemap-route-audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("SITEMAP_ROUTE_AUDIT=SUCCESS")
print(json.dumps(report,ensure_ascii=False,indent=2))
