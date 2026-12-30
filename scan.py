import json, urllib.request, xml.etree.ElementTree as ET, datetime, pathlib, re
from urllib.parse import urlparse
root=pathlib.Path(__file__).parent
feeds=json.loads((root/'sources.json').read_text())['feeds']
items=[]
for url in feeds:
 try:
  if urlparse(url).scheme!='https': continue
  req=urllib.request.Request(url,headers={'User-Agent':'AirdropAvcisi/2.0 (RSS reader)'})
  with urllib.request.urlopen(req,timeout=20) as resp: data=resp.read(1500000)
  doc=ET.fromstring(data)
  for entry in doc.findall('.//item')[:30]:
   title=(entry.findtext('title') or '').strip()
   link=(entry.findtext('link') or '').strip()
   if re.search(r'airdrop|token reward|learn.and.earn',title,re.I) and urlparse(link).scheme=='https':
    items.append({'title':title[:180],'url':link,'source':urlparse(url).hostname,'status':'Dogrulanmamis haber / uygunluk kontrolu gerekli'})
 except Exception as ex: print('Feed error:',url,type(ex).__name__)
seen=set(); unique=[]
for item in items:
 if item['url'] not in seen: seen.add(item['url']); unique.append(item)
(root/'feed.json').write_text(json.dumps({'updated':datetime.datetime.now(datetime.timezone.utc).isoformat(),'items':unique[:80]},ensure_ascii=False,indent=2),encoding='utf-8')
print('Found',len(unique),'unverified news mentions')
