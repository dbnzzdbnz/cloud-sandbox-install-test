import os,sys,re,json,hashlib
from pathlib import Path
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
template=api.read_bytes('uslugi/naruzhnaya-otdelka/exterior-service-template.php').decode('utf-8-sig')
replacements=[
('Фотографии взяты из галереи сайта и показывают примеры фасадных материалов и этапов работ. Применимость конкретного решения определяется после осмотра вашего дома.','Фотографии взяты из галереи сайта и показывают примеры интерьеров и этапов внутренней отделки. Конкретный состав работ определяется после осмотра помещения.'),
('Наружная отделка — с учётом основания и фасадных узлов','Внутренняя отделка — с учётом оснований и назначения помещения'),
('Опишите фасад, материал стен или желаемый вариант отделки...','Опишите помещение, тип поверхностей и планируемые работы...'),
('exterior-services-data.php','interior-services-data.php'),('$allExteriorServices','$allInteriorServices'),('naruzhnaya-otdelka','vnutrennyaya-otdelka'),('exterior-service-form-validation','interior-service-form-validation'),('data-exterior-service-form','data-interior-service-form'),('НАРУЖНАЯ ОТДЕЛКА','ВНУТРЕННЯЯ ОТДЕЛКА'),('Наружная отделка','Внутренняя отделка'),('Другие услуги наружной отделки','Другие услуги внутренней отделки'),('Все услуги наружной отделки','Все услуги внутренней отделки'),('детальных страниц наружной отделки','детальных страниц внутренней отделки'),('service-exterior-pages-v2.css','service-interior-pages-v2.css')]
for a,b in replacements:
 if a not in template: print('MISS:'+a)
 template=template.replace(a,b)
checked=re.sub(r'EXTERIOR_RELATED_[A-Z_]+','',template)
matches=[{'word':m.group(0),'context':checked[max(0,m.start()-250):min(len(checked),m.end()+300)].replace(chr(10),' ')} for m in re.finditer(r'наружн|фасад|exterior|naruzhn',checked,re.I)]
print(json.dumps({'count':len(matches),'matches':matches},ensure_ascii=False,indent=2))
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']);out.mkdir(parents=True,exist_ok=True)
(out/'remaining-exterior-wording.json').write_text(json.dumps(matches,ensure_ascii=False,indent=2),encoding='utf-8')