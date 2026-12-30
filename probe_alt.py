import requests, re, json
from sumber import UA
def P(*a): print("PROBE", *a, flush=True)
B="https://data.ojk.go.id/SJKPublic"; S=requests.Session(); S.headers.update(UA)
X={"X-Requested-With":"XMLHttpRequest"}
t=S.get(B+"/Dataset/Dataset",timeout=60).text
for i,sc in enumerate(re.findall(r"<script[^>]*>(.*?)</script>",t,re.S)):
    if re.search(r"GetGridMeasure|SaveMeasures|GetMetricData|Dataset/Dataset/Dataset|function ",sc) and "SJKPublic" in sc: P("SC",i,re.sub(r"\s+"," ",sc)[:9000])
for u in ["/WebSite/Public/DetailSJKSet?id=341","/Website/Public/Detail?id=341","/WebSite/Public/DetailSJKSet/341","/Dataset/Dataset/Dataset/341","/Website/Public/Detail/341"]:
    try:
        r=S.get(B+u,timeout=60); P("URL",u,r.status_code,len(r.text),r.url[:120],re.sub(r"\s+"," ",re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>"," ",r.text,flags=re.S))[:300])
        for m in sorted(set(re.findall(r'["\'](/SJKPublic/(?!assets|images|css|js)[^"\']+)["\']',r.text))): 
            if m not in t: P("   baru",m)
    except Exception as e: P("URL",u,"ERR",str(e)[:80])
