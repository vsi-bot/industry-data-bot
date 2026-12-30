import requests, re, json
from sumber import tv, UA
def P(*a): print("PROBE", *a, flush=True)
for s in ["NYMEX:JA1!","NYMEX:MJN1!","NYMEX:PPP1!","SGX:AMAF1!","NYMEX:A9N1!","NYMEX:A7E1!","SGX:M42F1!","NYMEX:EHL1!","SHFE:NI1!","ECONOMICS:IDCAR","ECONOMICS:IDMBKS"]:
    try: d=tv(s); k=sorted(d); P("TV",s,len(d),k[0],k[-1],d[k[-1]], [d[x] for x in k[-4:]])
    except Exception as e: P("TV",s,"X",str(e)[-70:])
B="https://data.ojk.go.id/SJKPublic"; S=requests.Session(); S.headers.update(UA)
for p in ["/Master/SPISPS","/Dataset/Dataset"]:
    try:
        r=S.get(B+p,timeout=60); t=r.text; P("OJK",p,r.status_code,len(t))
        P("  url",sorted(set(re.findall(r'["\'](/?SJKPublic/(?!assets|images)[^"\']+)["\']',t)))[:40])
        P("  file",re.findall(r'[^"\' ]+\.(?:xlsx?|pdf|zip|csv)[^"\' ]*',t)[:15])
        P("  teks",re.sub(r"\s+"," ",re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>"," ",t,flags=re.S))[:900])
        for m in re.finditer(r'(?:url|loadUrl)\s*:\s*["\']([^"\']+)["\']([^}]{0,250})',t): P("  ajax",m.group(1),re.sub(r"\s+"," ",m.group(2))[:200])
    except Exception as e: P("OJK",p,"ERR",str(e)[:100])
for p in ["/WebSite/Public/GetIndustriData","/WebSite/Public/GetSubAreaIndustri","/WebSite/Public/GetListSJKIndex","/WebSite/Home/GetRefAreaIndustriID"]:
    for m in ("get","post"):
        try: r=getattr(S,m)(B+p,timeout=40,headers={"X-Requested-With":"XMLHttpRequest"}); P("API",m,p,r.status_code,r.headers.get("content-type"),r.text[:700].replace("\n"," "))
        except Exception as e: P("API",p,"ERR",str(e)[:80])
