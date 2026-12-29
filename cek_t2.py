import requests, re, html
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
def bersih(x): return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x))).strip()
def tabel(t, n=4, r=8):
    for i, tb in enumerate(re.findall(r"<table.*?</table>", t, re.S)[:n]):
        print("  TABEL", i)
        for tr in re.findall(r"<tr.*?</tr>", tb, re.S)[:r]:
            print("    |", " | ".join(bersih(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, re.S))[:220])
g = lambda u: requests.get(u, headers=UA, timeout=60)
t = g("https://www.aisi.or.id/statistic/").text; print("=== AISI"); tabel(t, 3, 15)
print("   form:", re.findall(r'<select[^>]*name="([^"]+)"', t)[:5], re.findall(r'<option[^>]*value="(\d{4})"', t)[:12])
t = g("https://migas.esdm.go.id/post/harga-minyak-mentah").text; print("=== ICP"); tabel(t, 2, 20)
t = g("https://www.globaldairytrade.info/en/product-results/whole-milk-powder").text
print("=== GDT WMP", len(t), re.findall(r'https?://[^"\']*(?:api|json|csv|xls)[^"\']*', t)[:10]); print("  ", bersih(re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S))[:900])
t = g("https://ojk.go.id/id/kanal/perbankan/data-dan-statistik/statistik-perbankan-indonesia/default.aspx").text
print("=== SPI bulan", re.findall(r"Statistik-Perbankan-Indonesia---([A-Za-z]+-20\d\d)\.aspx", t)[:40], "| page links", re.findall(r'href="([^"]*(?:Page|page|\?p)[^"]*)"', t)[:5])
t = g("https://ojk.go.id/id/kanal/perbankan/data-dan-statistik/statistik-perbankan-indonesia/Pages/Statistik-Perbankan-Indonesia---Juni-2025.aspx").text
print("=== SPI Juni 2025 file:", [h for h in re.findall(r'href="([^"]+)"', t) if re.search(r"\.(xlsx?|pdf|zip)", h, re.I)][:10])
t = g("https://ojk.go.id/id/kanal/iknb/data-dan-statistik/lembaga-pembiayaan/Pages/PENGUMUMAN-Peralihan-Publikasi-Statistik-Lembaga-Pembiayaan.aspx").text
print("=== LP pengumuman:", bersih(re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S))[2500:3700])
for u in ["https://ojk.go.id/id/kanal/perbankan/data-dan-statistik/statistik-perbankan-syariah/default.aspx", "https://ojk.go.id/id/kanal/iknb/data-dan-statistik/asuransi/default.aspx", "https://ojk.go.id/id/data-dan-statistik/Default.aspx"]:
    t = g(u).text; print("=== ", u[-60:], re.findall(r'Pages/([^"]+?20\d\d)\.aspx', t)[:6])
