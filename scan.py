"""Airdrop Avcisi v6. Read-only discovery. Never claims or transfers assets."""
import json, re, html, pathlib, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from difflib import SequenceMatcher
BASE=pathlib.Path(__file__).resolve().parent
KEYS=('airdrop','token reward','giveaway','learn and earn','ücretsiz','kampanya','ödül','testnet','quest')
GUIDES=('best airdrops','top airdrops','upcoming airdrops','how to claim','airdrop guide','airdrop calendar')
COST=('deposit required','minimum deposit','net deposit','transfer at least','futures trading','trading volume','leverage','stake to earn','purchase required','para yatır','vadeli işlem','kaldıraç')
EXPIRED=('campaign ended','claim closed','registration closed','kampanya sona erdi')

def text(s):
    return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]*>',' ',s or ''))).strip()
def fetch(url):
    p=urllib.parse.urlsplit(url)
    if p.scheme!='https' or not p.hostname: raise ValueError('HTTPS gerekli')
    req=urllib.request.Request(url,headers={'User-Agent':'AirdropAvcisi/6.0 RSS reader'})
    with urllib.request.urlopen(req,timeout=20) as resp:
        if urllib.parse.urlsplit(resp.geturl()).scheme!='https': raise ValueError('Yonlendirme guvensiz')
        return resp.read(1200000)
def date(s):
    try:
        d=parsedate_to_datetime(s)
        if not d.tzinfo: d=d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc).isoformat()
    except (ValueError,TypeError,IndexError): return None

def classify(title,description,published,source):
    t=(title+' '+description).lower()
    if any(k in title.lower() for k in GUIDES): return 'review',['Genel rehber, tek kampanya degil']
    if any(k in t for k in COST): return 'rejected',['Metinde para veya riskli islem kosulu olabilir']
    if any(k in t for k in EXPIRED): return 'rejected',['Metinde kapanis ifadesi var']
    if published:
        try:
            if datetime.fromisoformat(published)<datetime.now(timezone.utc)-timedelta(days=60):
                return 'review',['Haber 60 gunden eski; guncel durum bilinmiyor']
        except ValueError: pass
    if 'binance.tr' in t or 'binance tr' in t or 'binance.tr' in source:
        return 'binance_tr',['Binance TR ile ilgili haber; resmi kosullar ve hesaba uygunluk dogrulanmadi']
    if any(k in t for k in ('metamask','ethereum','solana','polygon','base network','web3','testnet','wallet','airdrop')):
        return 'metamask',['Web3 adayi; MetaMask ag destegi, ucretsizligi ve odul gercekligi dogrulanmadi']
    return 'review',['Hangi cuzdana uygun oldugu belirsiz']

def main():
    config=json.loads((BASE/'sources.json').read_text(encoding='utf8'))
    feeds=config.get('feeds',[])
    if not isinstance(feeds,list) or not feeds: raise ValueError('feeds bos')
    # Optional curated references are metadata only; never blindly follow external URLs.
    curated=json.loads((BASE/'official_sources.json').read_text(encoding='utf8')) if (BASE/'official_sources.json').exists() else []
    if not isinstance(curated,list): curated=[]
    found=[]; successful=0
    for url in feeds:
        try:
            xml=ET.fromstring(fetch(url)); successful+=1
            for e in xml.findall('.//item')[:50]:
                title=text(e.findtext('title')); desc=text(e.findtext('description'))
                link=(e.findtext('link') or '').strip()
                if not any(k in (title+' '+desc).lower() for k in KEYS) or urllib.parse.urlsplit(link).scheme!='https': continue
                published=date(e.findtext('pubDate')); lane,reasons=classify(title,desc,published,url)
                official=None
                for c in curated:
                    if isinstance(c,dict) and len(str(c.get('keyword','')))>=5 and str(c['keyword']).lower() in title.lower() and urllib.parse.urlsplit(str(c.get('url',''))).scheme=='https':
                        official=c['url'];break
                found.append({'title':title[:200],'url':link,'source':urllib.parse.urlsplit(url).hostname,'published':published,'description':desc[:350], 'lane':lane,'category':{'binance_tr':'yellow','metamask':'yellow','review':'guide','rejected':'red'}[lane],'reasons':reasons,'official_url':official,'verified':False,'free_confirmed':False,'binance_tr_confirmed':False})
        except Exception as ex: print('Kaynak hatasi',url,type(ex).__name__,str(ex)[:120])
    if successful==0: raise RuntimeError('Tum kaynaklar basarisiz, onceki feed korunuyor')
    found.sort(key=lambda x:x['published'] or '',reverse=True)
    unique=[]; urls=set()
    for x in found:
        if x['url'] in urls or any(SequenceMatcher(None,x['title'].lower(),y['title'].lower()).ratio()>.91 for y in unique):continue
        urls.add(x['url']);unique.append(x)
        if len(unique)>=100:break
    counts={k:sum(x['lane']==k for x in unique) for k in ('binance_tr','metamask','review','rejected')}
    out={'version':'6.0','updated':datetime.now(timezone.utc).isoformat(),'summary':{'total':len(unique),**counts},'items':unique}
    (BASE/'feed.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
    print('Tarama:',out['summary'])
if __name__=='__main__':main()
