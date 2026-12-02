import os,sys,re,json,hashlib
from pathlib import Path
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
src=api.read_bytes('uslugi/naruzhnaya-otdelka/exterior-service-template.php').decode('utf-8-sig')
replacements=[
('Фотографии взяты из галереи сайта и показывают примеры фасадных материалов и этапов работ. Применимость конкретного решения определяется после осмотра вашего дома.','Фотографии взяты из галереи сайта и показывают примеры интерьеров и этапов внутренней отделки. Конкретный состав работ определяется после осмотра помещения.'),
('Наружная отделка — с учётом основания и фасадных узлов','Внутренняя отделка — с учётом оснований и назначения помещения'),
('Опишите фасад, материал стен или желаемый вариант отделки...','Опишите помещение, тип поверхностей и планируемые работы...'),
('exterior-services-data.php','interior-services-data.php'),('$allExteriorServices','$allInteriorServices'),('naruzhnaya-otdelka','vnutrennyaya-otdelka'),('exterior-service-form-validation','interior-service-form-validation'),('data-exterior-service-form','data-interior-service-form'),('НАРУЖНАЯ ОТДЕЛКА','ВНУТРЕННЯЯ ОТДЕЛКА'),('Наружная отделка','Внутренняя отделка'),('service-exterior-pages-v2.css','service-interior-pages-v2.css')]
for a,b in replacements:
 if a not in src: print('MISS:'+a)
 src=src.replace(a,b)
rs=src.find("$relatedTitles = json_decode(<<<'EXTERIOR_RELATED_TITLES'")
reend=src.find('\n\n?>',rs)
if rs>=0 and reend>=0: src=src[:rs]+'$relatedTitles = [];\\n$relatedDescriptions = []'+src[reend:]
matches=[(m.group(0),src[max(0,m.start()-160):min(len(src),m.end()+220)].replace('\\n',' ')) for m in re.finditer(r'наружн|фасад|exterior|naruzhn',src,re.I)]
print(json.dumps({'hash':hashlib.sha256(src.encode()).hexdigest(),'match_count':len(matches),'matches':matches},ensure_ascii=False,indent=2))
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']); out.mkdir(parents=True,exist_ok=True)
(out/'exterior-template-transformed-diagnostic.txt').write_text(src,encoding='utf-8')