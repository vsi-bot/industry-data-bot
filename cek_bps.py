import os, requests, json
K = os.getenv("BPS_API_KEY", "")
B = "https://webapi.bps.go.id/v1/api"
for var in [108, 2324, 1126]:
    r = requests.get(f"{B}/list/model/data/lang/ind/domain/0000/var/{var}/key/{K}", timeout=60); j = r.json()
    print("BPS VAR", var, r.status_code, j.get("data-availability"), "|", [x.get("label") for x in j.get("var", [])])
    for k in ["vervar", "turvar", "tahun", "turtahun"]:
        v = j.get(k) or []
        print("   ", k, len(v), [(x.get("val"), x.get("label")) for x in v][:40])
    dc = j.get("datacontent") or {}
    print("    datacontent", len(dc), list(dc.items())[:6])
