import os, requests, urllib.parse
K = os.getenv("BPS_API_KEY", "")
print("SECRET BPS_API_KEY ada:", bool(K), "| INDUSTRI_SHEETS_URL ada:", bool(os.getenv("INDUSTRI_SHEETS_URL")), "| TOKEN ada:", bool(os.getenv("INDUSTRI_SHEETS_TOKEN")))
B = "https://webapi.bps.go.id/v1/api"
for kw in ["PDB menurut pengeluaran", "laju pertumbuhan PDB", "pengeluaran konsumsi rumah tangga", "ekspor menurut komoditas", "berat bersih ekspor", "bahan bakar mineral", "volume ekspor", "informal", "status pekerjaan", "pekerja"]:
    for model in ["var", "statictable"]:
        u = f"{B}/list/model/{model}/lang/ind/domain/0000/keyword/{urllib.parse.quote(kw)}/key/{K}"
        try:
            r = requests.get(u, timeout=40); j = r.json()
            d = j.get("data")
            if not isinstance(d, list) or len(d) < 2:
                print("BPS", model, kw, r.status_code, str(j)[:150]); continue
            print("BPS", model, kw, "halaman", d[0])
            for x in d[1][:12]:
                print("   ", x.get("var_id") or x.get("table_id"), "|", (x.get("title") or "")[:110], "|", x.get("unit", ""), "|", x.get("sub_name", ""), "|", x.get("updt_date", ""))
            if d[0].get("pages",1)>1: print("    ... halaman", d[0])
        except Exception as e:
            print("BPS", model, kw, "ERR", e)
