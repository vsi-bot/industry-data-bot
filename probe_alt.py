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
for m in [341,338,340,1458,351,355,359,52,58,71,441,72,69]:
    ref=f"{B}/Dataset/Dataset/Dataset/{m}"
    try:
        t=S.get(ref,timeout=60).text
        k=re.search(r'"catalog":"([^"]+)","cube":"([^"]+)"',t)
        if not k: P("METRIC",m,"tanpa cube",re.findall(r'"catalog"[^}]{0,200}',t)[:1]); continue
        cat,cube=k.groups(); P("METRIC",m,cat,cube,re.search(r'var satuan = "([^"]*)"',t).group(1) if re.search(r'var satuan = "([^"]*)"',t) else "", re.findall(r'"dataField":"([^"]+)"',t)[:12])
        P("  measures",[x.get("MEASURE_CAPTION") for x in disc(cat,cube,"MDSCHEMA_MEASURES",ref)])
        hs=[x for x in disc(cat,cube,"MDSCHEMA_HIERARCHIES",ref) if x.get("DIMENSION_TYPE")!="2"]
        for h in hs[:25]:
            u=h["HIERARCHY_UNIQUE_NAME"]
            r=mdx(cat,f"SELECT {{}} ON COLUMNS, {u}.MEMBERS ON ROWS FROM [{cube}]",ref)
            c=re.findall(r"<Caption>([^<]*)</Caption>",r.text)
            P("   dim",u,len(c),c[:28]+(["...",]+c[-3:] if len(c)>28 else []) if c else r.text[:200])
    except Exception as e: P("METRIC",m,"ERR",repr(e)[:200])
