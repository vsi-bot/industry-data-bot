import requests, time, re
from sumber import tv, UA
def y(sim):
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sim}", params={"period1": 0, "period2": int(time.time()), "interval": "1d"}, headers=UA, timeout=40)
    res = r.json()["chart"]["result"][0]; ts = res.get("timestamp") or []
    print("YAHOO", sim, len(ts), ts[:1], ts[-1:])
for s in ["MTF=F", "GC=F", "BZ=F"]:
    try: y(s)
    except Exception as e: print("YAHOO", s, e)
for q in ["action=table&field=LME_Ni_cash&year=2015", "action=show_table&field=LME_Ni_cash&year=2015", "field=LME_Ni_cash&action=table&jahr=2015", "action=averages&field=LME_Ni_cash"]:
    r = requests.get("https://www.westmetall.com/en/markdaten.php?" + q, headers=UA, timeout=40)
    yrs = sorted(set(re.findall(r"\b(20\d\d)\b", r.text)))
    print("WM", q, r.status_code, len(r.text), yrs[:3], yrs[-3:], re.findall(r'href="[^"]*year[^"]*"', r.text)[:3])
for s in ["LME:NI1!", "LME:CA1!", "LME:SN1!", "LME:AH1!", "NYMEX:ALW1!", "COMEX:ALW1!", "SGX:ACF1!", "CBOT:EH1!", "SHFE:SP1!", "COMEX:NI1!", "MCX:NICKEL1!"]:
    try:
        d = tv(s); k = sorted(d); print("TV", s, len(d), k[0], k[-1], d[k[-1]])
    except Exception as e: print("TV", s, "X", str(e)[:100])
