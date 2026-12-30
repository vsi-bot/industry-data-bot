import requests, re, html
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
def bersih(x): return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x))).strip()
for u in ["https://www.minerba.esdm.go.id/harga_acuan", "https://www.minerba.esdm.go.id/", "https://minerba.esdm.go.id/harga_acuan",
          "https://jdih.esdm.go.id/dokumen/peraturan?DokumenSearch%5Bjenis_peraturan%5D=176&DokumenSearch%5Bjudul%5D=harga+mineral+logam+dan+batubara+acuan"]:
    try:
        r = requests.get(u, headers=UA, timeout=40); t = r.text
        print("===", u, r.status_code, len(t), "| tabel", t.count("<table"), "| maint", bool(re.search(r"maintenance|perbaikan|pemeliharaan", t, re.I)))
        print("   T", bersih(re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S))[:500])
        for tb in re.findall(r"<table.*?</table>", t, re.S)[:2]:
            for tr in re.findall(r"<tr.*?</tr>", tb, re.S)[:6]:
                print("   |", " | ".join(bersih(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, re.S))[:200])
        print("   L", [(h[:90], bersih(x)[:70]) for h, x in re.findall(r'href="([^"]+)"[^>]*>(.*?)</a>', t, re.S) if re.search(r"hba|acuan|hpm|download|view\?id", h + x, re.I)][:8])
    except Exception as e:
        print("===", u, "ERR", e)
