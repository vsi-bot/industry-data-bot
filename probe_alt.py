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
seri(341,BU,"BU_DanaPihakKetiga","Dana Pihak Ketiga","[KBMI].[KBMI].MEMBERS")
seri(340,BU,"BU_KreditdanPembiayaanEntitas","Kredit dan Pembiayaan Entitas","[Kualitas Kredit].[Kualitas Kredit].MEMBERS")
seri(340,BU,"BU_KreditdanPembiayaanEntitas","Kredit dan Pembiayaan Entitas","[Kategori UMKM].[Jenis Usaha].MEMBERS")
seri(340,BU,"BU_KreditdanPembiayaanEntitas","Kredit dan Pembiayaan Entitas","[Sektor Ekonomi].[Sektor Ekonomi].MEMBERS")
seri(1458,BU,"BU_SukuBunga_KreditdanPembiayaan","Suku Bunga","[Sektor Ekonomi].[Sektor Ekonomi].MEMBERS",",[Mata Uang].[Mata Uang].&[001. Rupiah]")
seri(1458,BU,"BU_SukuBunga_KreditdanPembiayaan","Suku Bunga","[Jenis Penggunaan].[Jenis Penggunaan].MEMBERS",",[Mata Uang].[Mata Uang].&[001. Rupiah]")
for a in ["Total Pembiayaan Berdasarkan Jenis Akad","Total Pembiayaan Berdasarkan Sektor Ekonomi"]: seri(355,BU,"BU_Syariah_PembiayaanEntitas",a,"[Kategori Bank].[Kategori Bank].MEMBERS")
seri(351,BU,"BU_Syariah_RasioKeuangan","Rasio Keuangan","[Akun].[Akun].MEMBERS",",[Kategori Bank].[Kategori Bank].&[BUS]")
seri(52,SJ,"Asuransi_Premi dan Klaim","Nilai Premi dan Klaim","[Akun].[Akun].MEMBERS",",[Jenis Usaha].[Jenis Usaha].&[Asuransi Umum]")
