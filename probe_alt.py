import os, requests, urllib.parse, time, re
from sumber import tv, UA
def P(*a): print("PROBE", *a, flush=True)
for s in ["ECONOMICS:IDCARS","ECONOMICS:IDTVS","ECONOMICS:IDMPMI","ECONOMICS:IDMANPMI","ECONOMICS:IDBCOI","ECONOMICS:IDCCI","ECONOMICS:IDRSYY","ECONOMICS:IDLG","ECONOMICS:IDHPI","ECONOMICS:IDRPPYY","ECONOMICS:IDRPI","ECONOMICS:IDM2","ECONOMICS:IDCOP","ECONOMICS:IDCP","ECONOMICS:IDELEP","ECONOMICS:IDFDI","ECONOMICS:IDFDIYY","ECONOMICS:IDMS","ECONOMICS:IDLPS","ECONOMICS:IDCBBS","ECONOMICS:IDGCP",
          "NYMEX:JNC1!","NYMEX:NCP1!","NYMEX:MNC1!","NYMEX:C01!","NYMEX:PP1!","DCE:PP1!","DCE:L1!","DCE:EG1!","NYMEX:AFE1!","NYMEX:MB1!","NYMEX:PG1!","NYMEX:B01!","CBOT:EH1!","NYMEX:CU1!","CBOT:ZC1!","ICEUS:SB1!","TVC:BDIY","INDEX:BDI","LME:NI1!","SGX:FEF1!","NYMEX:FL1!","CME:PLP1!","BURSA:FPOL1!"]:
    try:
        d = tv(s); k = sorted(d); P("TV", s, len(d), k[0], k[-1], d[k[-1]])
    except Exception as e: P("TV", s, "X", str(e)[:90])
for n,u in {"NOAA ONI":"https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt","NOAA ONI2":"https://psl.noaa.gov/data/correlation/oni.data",
  "BIS harga properti ID":"https://stats.bis.org/api/v2/data/dataflow/BIS/WS_SPP/1.0/Q.ID.N.628?format=csv","BIS kredit ID":"https://stats.bis.org/api/v2/data/dataflow/BIS/WS_TC/2.0/Q.ID.P.A.M.770.A?format=csv",
  "IMF FSI NPL":"https://api.imf.org/external/sdmx/2.1/data/FSI/","WB pink":"https://www.worldbank.org/en/research/commodity-markets",
  "WB NPL ID":"https://api.worldbank.org/v2/country/IDN/indicator/FB.AST.NPER.ZS?format=json","WB kontainer":"https://api.worldbank.org/v2/country/IDN/indicator/IS.SHP.GOOD.TU?format=json",
  "JODI":"https://www.jodidata.org/","OJK data":"https://data.ojk.go.id/","OJK portal":"https://data.ojk.go.id/SJKPublic","OJK statistik":"https://ojk.go.id/id/data-dan-statistik/Default.aspx",
  "SSE SCFI":"https://en.sse.net.cn/indices/scfinew.jsp","Bapanas api":"https://api-panelhargav2.badanpangan.go.id/api/front/harga-pangan-informasi?province_id=&city_id=&level_harga_id=1",
  "PIHPS":"https://www.bi.go.id/hargapangan","BKPM":"https://nswi.bkpm.go.id/data_statistik","Kemenkeu APBN KiTa":"https://media.kemenkeu.go.id/","data.go.id":"https://data.go.id/","satudata ESDM":"https://satudata.esdm.go.id/","Handbook ESDM":"https://www.esdm.go.id/id/publikasi/handbook-of-energy-economic-statistics-of-indonesia"}.items():
    try:
        r = requests.get(u, headers=UA, timeout=35); t=r.text
        P("WEB", n, r.status_code, len(t), re.findall(r'https?://[^"\' ]*(?:Monthly|pink)[^"\' ]*xlsx', t)[:2], repr(re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",t))[-220 if "BIS" in n or "ONI" in n else 0:][:220]))
    except Exception as e: P("WEB", n, "ERR", type(e).__name__)
K=os.getenv("BPS_API_KEY",""); B="https://webapi.bps.go.id/v1/api"
for kw in ["harga properti","batu bara","listrik","peti kemas","penanaman modal asing","konstruksi","semen","kredit","simpanan","jagung","ayam","sawit","lifting","minyak bumi","rokok","telepon seluler","internet","rumah sakit","kendaraan bermotor","asuransi"]:
    for c in range(3):
        try:
            d=requests.get(f"{B}/list/model/var/lang/ind/domain/0000/keyword/{urllib.parse.quote(kw)}/key/{K}",timeout=40).json().get("data")
            if isinstance(d,list) and len(d)>1:
                P("BPS",kw,d[0].get("total"),"; ".join(f"{x.get('var_id')}:{x.get('title','')[:75]}[{x.get('unit','')}]" for x in d[1][:9]))
            else: P("BPS",kw,"kosong")
            break
        except Exception as e:
            if c==2: P("BPS",kw,"ERR",type(e).__name__)
            time.sleep(4)
