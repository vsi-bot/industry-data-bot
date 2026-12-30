import requests, re, json, html
import xml.etree.ElementTree as ET
from sumber import UA
def P(*a): print("PROBE", *a, flush=True)
B="https://data.ojk.go.id/SJKPublic"; S=requests.Session(); S.headers.update(UA)
def xmla(body,ref):
    env=f'<Envelope xmlns="http://schemas.xmlsoap.org/soap/envelope/"><Body>{body}</Body></Envelope>'
    r=S.post(B+"/datasource/",data=env.encode(),timeout=120,headers={"Content-Type":"text/xml","X-Requested-With":"XMLHttpRequest","Referer":ref,"Origin":"https://data.ojk.go.id"})
    return r
def disc(cat,cube,tipe,ref):
    r=xmla(f'<Discover xmlns="urn:schemas-microsoft-com:xml-analysis"><RequestType>{tipe}</RequestType><Restrictions><RestrictionList><CATALOG_NAME>{cat}</CATALOG_NAME><CUBE_NAME>{cube}</CUBE_NAME></RestrictionList></Restrictions><Properties><PropertyList><Catalog>{cat}</Catalog><Format>Tabular</Format></PropertyList></Properties></Discover>',ref)
    if b"<row" not in r.content: P("  X",tipe,r.status_code,r.text[:300]); return []
    out=[]
    for row in ET.fromstring(r.content).iter():
        if row.tag.endswith("}row"): out.append({c.tag.split("}")[1]:c.text for c in row})
    return out
def mdx(cat,q,ref):
    return xmla(f'<Execute xmlns="urn:schemas-microsoft-com:xml-analysis"><Command><Statement>{html.escape(q,quote=False)}</Statement></Command><Properties><PropertyList><Catalog>{cat}</Catalog><Format>Multidimensional</Format></PropertyList></Properties></Execute>',ref)

def seri(m,cat,cube,meas,kol,where=""):
    ref=f"{B}/Dataset/Dataset/Dataset/{m}"
    r=mdx(cat,f"SELECT {{{kol}}} ON COLUMNS, NON EMPTY [Bulan].[Bulan].[Bulan].MEMBERS ON ROWS FROM [{cube}] WHERE ([Measures].[{meas}]{where})",ref)
    x=ET.fromstring(r.content); ns={"m":"urn:schemas-microsoft-com:xml-analysis:mddataset"}
    if "Fault" in r.text or not x.findall(".//m:Axis",ns): P("FAULT",m,re.sub(r"<[^>]+>"," ",r.text)[:400]); return
    ax=[[ [c.text for c in t.findall(".//m:Caption",ns)][0] for t in a.findall(".//m:Tuple",ns)] for a in x.findall(".//m:Axis",ns) if a.get("name")!="SlicerAxis"]
    n=len(ax[0]); v={int(c.get("CellOrdinal")):c.find("m:Value",ns).text for c in x.findall(".//m:Cell",ns) if c.find("m:Value",ns) is not None}
    P("SERI",m,cube,where,"kolom",ax[0],"baris",len(ax[1]))
    for i in ([0,1,2,12] if len(ax[1])>20 else [0])+list(range(max(0,len(ax[1])-14),len(ax[1]))): P("   ",ax[1][i],[v.get(i*n+k) for k in range(n)])

BU="PORTALSJKCUBE_BU"; SJ="PORTALSJKCUBE"
seri(1458,BU,"BU_SukuBunga_KreditdanPembiayaan","Suku Bunga","[Jenis Penggunaan].[Jenis Penggunaan].MEMBERS",",[Mata Uang].[Mata Uang].&[001. Rupiah]")
seri(441,SJ,"PP_PiutangPembiayaanNeto","Piutang Pembiayaan Neto","[Jenis Usaha].[Jenis Usaha].MEMBERS")
seri(71,SJ,"PP_Piutang Pembiayaan","Piutang Pembiayaan","[Kategori Usaha Debitur].[Kategori Usaha Debitur].MEMBERS")
seri(69,SJ,"PP_Kinerja Entitas","Rasio Keuangan","[Akun].[Akun].MEMBERS")
seri(52,SJ,"Asuransi_Premi dan Klaim","Nilai Premi dan Klaim","[Akun].[Akun].MEMBERS",",[Jenis Usaha].[Jenis Usaha].&[Asuransi Umum]")
import io, openpyxl
g=S.get(B+"/Master/SPISPS/GetGridData",timeout=60).json()["data"]
idx={(x["PeriodeTahun"],x["PeriodeBulan"]):x for x in g if "PDF" not in x["DisplayLabelName"]}
P("ARSIP",sorted(idx)[:5],sorted(idx)[-3:],len(idx))
for per in [(2022,12),(2021,12),(2018,12),(2015,12)]:
    x=idx.get(per); 
    if not x: P("tak ada",per); continue
    f=S.get(f"{B}/Master/SPISPS/Download/{x['SpispsId']}",timeout=180); P("FILE",per,f.headers.get("content-disposition"),f.content[:4])
    try:
        wb=openpyxl.load_workbook(io.BytesIO(f.content),read_only=True,data_only=True)
    except Exception as e: P("  bukan xlsx",str(e)[:80]); continue
    for ws in wb:
        if not re.search(r"keg|kinerja|kredit j|umkm kel|umkm jp|JPOP|JP-OP",ws.title,re.I): continue
        n=0
        for row in ws.iter_rows(max_row=400,max_col=22,values_only=True):
            j=" ".join(str(c) for c in row[:5] if c is not None)
            if re.search(r"NPL|Non Performing|Dana Pihak Ketiga|Third Party|^Kredit|Pemilikan Rumah|Rumah Tinggal|Total UMKM|2022|2021|Des",j+" ".join(str(c) for c in row if c is not None)[:200],re.I) and n<14:
                n+=1; P("  ",ws.title,"|",[str(c)[:26] for c in row if c is not None][:16])
