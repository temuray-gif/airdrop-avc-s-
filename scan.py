"""Airdrop Avcisi v7. Read-only, conservative campaign screening."""
import json, pathlib, re, html, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from datetime import datetime,timezone
from email.utils import parsedate_to_datetime
ROOT=pathlib.Path(__file__).resolve().parent
KEYS=('airdrop','campaign','kampanya','ödül','testnet','quest')
RISK=('deposit required','minimum deposit','transfer at least','trading volume','futures trading','staking required','purchase required','para yatır','satın al','vadeli işlem')
GUIDE=('best airdrops','upcoming airdrops','how to claim','airdrop guide','top airdrops')
FREE=('no deposit required','free testnet','free quest','daily check-in','social tasks','ücretsiz görev','ücretsiz katılım')

def clean(s):return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]*>',' ',s or ''))).strip()
def fetch(url):
 p=urllib.parse.urlsplit(url)
 if p.scheme!='https' or not p.hostname:raise ValueError('HTTPS required')
 req=urllib.request.Request(url,headers={'User-Agent':'AirdropAvcisi/7.0 RSS reader'})
 with urllib.request.urlopen(req,timeout=18) as res:return res.read(1000000)
def date(s):
 try:
  d=parsedate_to_datetime(s)
  if d.tzinfo is None:d=d.replace(tzinfo=timezone.utc)
  return d.astimezone(timezone.utc).isoformat()
 except (ValueError,TypeError,IndexError):return None

def evaluate(c):
 today=datetime.now(timezone.utc).date().isoformat()
 reasons=[]
 if c.get('end_date') and c['end_date']<today:reasons.append('Kampanya bitis tarihi gecti')
 if c.get('requires_funds') is True:reasons.append('Sermaye/alim/yatirma kosulu var')
 if c.get('turkey_eligible') is False:reasons.append('Turkiye icin uygun degil')
 if reasons:return 'excluded',reasons
 # Do not infer eligibility, wallet support, or reward from keyword matches.
 required=('official_url','channel','network','reward_type','end_date','turkey_eligible','requires_funds')
 if any(c.get(k) is None or c.get(k)=='' for k in required):return 'review',['Resmi sartlar, Turkiye uygunlugu veya ag bilgisi eksik']
 if c.get('requires_funds') is not False:return 'review',['Ucretsiz katilim dogrulanmadi']
 if c.get('reward_type') not in ('transferable_token','points','voucher'):return 'review',['Odul tipi ve cekim durumu incelenmeli']
 # Still human verification needed for safety, only curated candidates.
 return 'review',['Kosullar kaydedildi; guncel resmi sayfa ve odul aktarimi manuel dogrulanmali']

def main():
 data=json.loads((ROOT/'campaigns.json').read_text(encoding='utf8'))
 campaigns=data.get('campaigns',[])
 output=[]
 for c in campaigns:
  status,reasons=evaluate(c)
  output.append({**c,'status':status,'reasons':reasons,'source_type':'curated_official_reference'})
 config=json.loads((ROOT/'sources.json').read_text(encoding='utf8'))
 suggestions=[];ok=0
 for url in config.get('feeds',[]):
  try:
   doc=ET.fromstring(fetch(url));ok+=1
   for e in doc.findall('.//item')[:35]:
    title=clean(e.findtext('title'));desc=clean(e.findtext('description'));link=(e.findtext('link') or '').strip();t=(title+' '+desc).lower()
    if not any(k in t for k in KEYS) or urllib.parse.urlsplit(link).scheme!='https':continue
    reason='Genel rehber' if any(k in title.lower() for k in GUIDE) else 'Para veya islem kosulu olabilir' if any(k in t for k in RISK) else 'Ucretsiz gorev ifadesi var; dogrulanmadi' if any(k in t for k in FREE) else 'Kosullar bilinmiyor'
    suggestions.append({'title':title[:180],'url':link,'published':date(e.findtext('pubDate')),'reason':reason,'status':'unverified','channel':'unknown','network':'unknown','source_type':'news'})
  except Exception as ex:print('RSS error:',type(ex).__name__,str(ex)[:100])
 # RSS failures do not erase curated data, but expose scan health.
 seen=set();dedup=[]
 for x in suggestions:
  if x['url'] not in seen:seen.add(x['url']);dedup.append(x)
 out={'version':'7.0','updated':datetime.now(timezone.utc).isoformat(),'rss_sources_ok':ok,'campaigns':output,'unverified_news':dedup[:50]}
 (ROOT/'feed.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
 print('v7:',len(output),'curated campaigns,',len(dedup),'unverified news; RSS ok:',ok)
if __name__=='__main__':main()
