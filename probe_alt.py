import os, requests, time, re, io, json
from sumber import tv, UA
def P(*a): print("PROBE", *a, flush=True)
H=dict(UA, Origin="https://www.tradingview.com", Referer="https://www.tradingview.com/")
seen={}
for q in ["indonesia car","indonesia manufacturing pmi","indonesia non performing loans","indonesia deposit","indonesia house price","indonesia motorbike","indonesia coal","indonesia crude oil production","indonesia cement","indonesia electricity","indonesia foreign direct investment","indonesia loans","indonesia mortgage","indonesia retail","indonesia construction","indonesia government spending","indonesia lending rate"]:
    try:
        j=requests.get("https://symbol-search.tradingview.com/symbol_search/v3/",params={"text":q,"search_type":"economic","hl":0,"lang":"en"},headers=H,timeout=30)
        for s in j.json().get("symbols",[]):
            if s.get("country","ID")=="ID" or s.get("symbol","").startswith("ID"): seen[s["symbol"]]=s.get("description")
        if j.status_code!=200: P("SEARCH",q,j.status_code)
    except Exception as e: P("SEARCH",q,"ERR",str(e)[:80])
P("SIMBOL",seen)
for q in ["naphtha","propane","ethanol","polypropylene","ammonia","urea","nickel pig iron","pulp","thermal coal","corn dalian"]:
    try:
        j=requests.get("https://symbol-search.tradingview.com/symbol_search/v3/",params={"text":q,"search_type":"futures","hl":0,"lang":"en"},headers=H,timeout=30).json()
        P("FUT",q,[(s.get("exchange"),s["symbol"],s.get("description","")[:45]) for s in j.get("symbols",[])[:8]])
    except Exception as e: P("FUT",q,"ERR",str(e)[:80])
for s in seen:
    if re.search(r"car|vehicle|pmi|non.perf|deposit|house|hous|motor|coal|crude|cement|electric|direct inv|loan|mortg|construct|lending",seen[s] or "",re.I):
        try: d=tv("ECONOMICS:"+s); k=sorted(d); P("TV",s,seen[s],len(d),k[0],k[-1],d[k[-1]])
        except Exception as e: P("TV",s,seen[s],"X",str(e)[-60:])
import openpyxl
try:
    c=requests.get("https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx",headers=UA,timeout=60).content
    ws=openpyxl.load_workbook(io.BytesIO(c),read_only=True,data_only=True)["Monthly Prices"]; rows=list(ws.iter_rows(values_only=True))
    h=next(r for r in rows if r and any(isinstance(x,str) and "Crude oil" in x for x in r)); last=[r for r in rows if r[0]][-1]
    P("PINK",last[0],list(zip(h,last))[1:])
except Exception as e: P("PINK ERR",e)
K=os.getenv("BPS_API_KEY",""); B="https://webapi.bps.go.id/v1/api"
def g(p):
    for i in range(5):
        try:
            r=requests.get(f"{B}/{p}/key/{K}",timeout=40); r.raise_for_status(); return r.json()
        except Exception: time.sleep(3)
    return {}
for v in [2549,2547,1960,1962,691,1970,383,2505,2507,673]:
    d=g(f"list/model/th/lang/ind/domain/0000/var/{v}/page/1").get("data") or []
    if len(d)<2: P("BPS",v,"gagal"); continue
    pg=d[0].get("pages",1); th=d[1]+((g(f"list/model/th/lang/ind/domain/0000/var/{v}/page/{pg}").get("data") or [0,[]])[1] if pg>1 else [])
    m=max(th,key=lambda x:int(x["th_id"])); j=g(f"list/model/data/lang/ind/domain/0000/var/{v}/th/{m['th_id']}")
    P("BPS",v,"tahun",min(x["th"] for x in th),"-",m["th"],[x.get("label") for x in j.get("var",[])],"baris",[x["label"][:40] for x in j.get("vervar",[])][:14],"sub",[x["label"] for x in j.get("turvar",[])][:5],"periode",[x["label"] for x in j.get("turtahun",[])],"n",len(j.get("datacontent") or {}),list((j.get("datacontent") or {}).items())[-2:])
for n,u in {"SCFI":"https://en.sse.net.cn/currentIndex?indexName=scfi","OJK":"https://data.ojk.go.id/SJKPublic"}.items():
    r=requests.get(u,headers=dict(UA,**{"X-Requested-With":"XMLHttpRequest"}),timeout=40); t=r.text
    P(n,r.status_code,r.headers.get("content-type"),t[:500].replace("\n"," ") if n=="SCFI" else [ (h[:90],re.sub(r"<[^>]+>|\s+"," ",x).strip()[:70]) for h,x in re.findall(r'href="([^"]+)"[^>]*>(.*?)</a>',t,re.S)][:40])
    if n=="OJK": P("OJK teks",re.sub(r"\s+"," ",re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>"," ",t,flags=re.S))[:900]); P("OJK url",sorted(set(re.findall(r'["\'](/?SJKPublic/[^"\']+)["\']',t)))[:30])
