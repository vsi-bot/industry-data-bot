import requests, re, html
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
def show(nama, url, pola=None, n=25):
    try:
        r = requests.get(url, headers=UA, timeout=40)
        t = r.text
        print(f"=== {nama} {r.status_code} {len(t)} {r.url}")
        print("   tabel:", t.count("<table"), "| xlsx:", len(re.findall(r'\.xlsx?', t, re.I)), "| pdf:", len(re.findall(r'\.pdf', t, re.I)))
        links = re.findall(r'href="([^"]+)"[^>]*>(.*?)</a>', t, re.S)
        k = 0
        for h, x in links:
            x = re.sub(r"<[^>]+>|\s+", " ", x).strip()
            if pola and not re.search(pola, h + " " + x, re.I):
                continue
            print("   L", h[:150], "|", x[:80]); k += 1
            if k >= n: break
        txt = re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", t, flags=re.S))
        print("   T", html.unescape(txt)[:700])
    except Exception as e:
        print(f"=== {nama} ERR {e}")
show("HBA", "https://www.minerba.esdm.go.id/harga_acuan", r"hba|harga|acuan|hpm")
show("MODI", "https://modi.esdm.go.id/", r"produksi|data|statistik")
show("OJK SPI", "https://ojk.go.id/id/kanal/perbankan/data-dan-statistik/statistik-perbankan-indonesia/default.aspx", r"statistik-perbankan-indonesia/|SPI")
show("OJK IKNB", "https://ojk.go.id/id/kanal/iknb/data-dan-statistik/lembaga-pembiayaan/default.aspx", r"lembaga-pembiayaan/|statistik")
show("Gaikindo", "https://www.gaikindo.or.id/indonesian-automobile-industry-data/", r"data|wholesal|retail|xls|pdf")
show("AISI", "https://www.aisi.or.id/statistic/", r"statistic|domestic|export|xls|pdf")
show("GDT", "https://www.globaldairytrade.info/en/product-results/", r"result|download|csv|xls|api")
show("ESDM ICP", "https://migas.esdm.go.id/post/harga-minyak-mentah", r"icp|harga")
