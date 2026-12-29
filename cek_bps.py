import os, requests, json
K = os.getenv("BPS_API_KEY", "")
B = "https://webapi.bps.go.id/v1/api"
for var in [108, 2324, 1126]:
    r = requests.get(f"{B}/list/model/data/lang/ind/domain/0000/var/{var}/key/{K}", timeout=60)
    print("BPS ERR", var, r.text[:200])
    t = requests.get(f"{B}/list/model/th/lang/ind/domain/0000/var/{var}/key/{K}", timeout=60).json()
    d = t.get("data") or [{}, []]
    ths = d[1] if len(d) > 1 else []
    print("BPS TH", var, d[0], [(x.get("th_id"), x.get("th")) for x in ths][:60])
    if ths:
        ids = [str(x["th_id"]) for x in ths][:3]
        for th in [";".join(ids), ids[0]]:
            r = requests.get(f"{B}/list/model/data/lang/ind/domain/0000/var/{var}/th/{th}/key/{K}", timeout=60); j = r.json()
            print("BPS DATA", var, "th", th, r.status_code, j.get("data-availability"), [x.get("label") for x in j.get("var", [])], str(j)[:150] if r.status_code != 200 else "")
            for k in ["vervar", "turvar", "tahun", "turtahun"]:
                v = j.get(k) or []
                print("    ", k, len(v), [(x.get("val"), x.get("label")) for x in v][:45])
            dc = j.get("datacontent") or {}
            print("     datacontent", len(dc), list(dc.items())[:5])
