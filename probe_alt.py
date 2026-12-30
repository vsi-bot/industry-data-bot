import requests, re, json
from sumber import UA
def P(*a): print("PROBE", *a, flush=True)
B="https://data.ojk.go.id/SJKPublic"; S=requests.Session(); S.headers.update(UA)
g=lambda u,**p:S.get(B+u,params=p,timeout=60,headers={"X-Requested-With":"XMLHttpRequest"})
for m in [341,338,340,1458]:
    r=g("/Dataset/Dataset/GetGridMeasure",refMetricId=m); P("MEASURE",m,r.status_code,r.text[:1500])
t=S.get(B+"/Dataset/Dataset/Dataset/341",timeout=60).text
for i,sc in enumerate(re.findall(r"<script[^>]*>(.*?)</script>",t,re.S)):
    if re.search(r"pivot|datasource|GetDynamic|GetListPosisi|Freeze|Satuan",sc,re.I): P("SC",i,re.sub(r"\s+"," ",sc)[:16000])
