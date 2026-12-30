import requests, re, json, io, zipfile
from sumber import UA
def P(*a): print("PROBE", *a, flush=True)
B="https://data.ojk.go.id/SJKPublic"; S=requests.Session(); S.headers.update(UA)
t=S.get(B+"/Master/SPISPS",timeout=60).text
for m in re.finditer(r'(GetGridData|SPISPS/Download)',t): P("KODE",re.sub(r"\s+"," ",t[max(0,m.start()-350):m.start()+350]))
r=S.get(B+"/Master/SPISPS/GetGridData",timeout=60,headers={"X-Requested-With":"XMLHttpRequest"}); P("GRID",r.status_code,r.headers.get("content-type"),r.text[:1500])
try:
    d=r.json(); d=d.get("data",d) if isinstance(d,dict) else d; P("N",len(d))
    for x in d[:6]+d[-3:]: P("BARIS",json.dumps(x)[:400])
    ids=[next((v for k,v in x.items() if re.search(r"id$",k,re.I)),None) for x in d]
    for i in ids[:2]:
        f=S.get(f"{B}/Master/SPISPS/Download/{i}",timeout=120); P("UNDUH",i,f.status_code,f.headers.get("content-type"),f.headers.get("content-disposition"),len(f.content),f.content[:4])
        if f.content[:2]==b"PK":
            z=zipfile.ZipFile(io.BytesIO(f.content)); P("ZIP",z.namelist()[:12])
            try:
                import openpyxl; wb=openpyxl.load_workbook(io.BytesIO(f.content),read_only=True); P("SHEET",len(wb.sheetnames),wb.sheetnames[:80])
            except Exception as e: P("bukan xlsx",str(e)[:80])
except Exception as e: P("ERR",repr(e)[:200])
j=S.get(B+"/WebSite/Public/GetIndustriData",timeout=60).json()["data"]
for x in j: P("DATASET",x["IndustriParentName"],"/",x["IndustriName"],"|",[(p["MetricID"],p["MetricName"][:60],p["dateStr"]) for p in x["poss"]][:25])
