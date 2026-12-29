import requests, re, html, io
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
def bersih(x): return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x))).strip()
g = lambda u: requests.get(u, headers=UA, timeout=60)
t = g("https://www.aisi.or.id/statistic/").text
for m in re.finditer(r"<table", t):
    print("AISI sebelum tabel:", bersih(t[max(0, m.start()-400):m.start()])[-120:])
t = g("https://ojk.go.id/id/kanal/iknb/data-dan-statistik/lembaga-pembiayaan/Pages/PENGUMUMAN-Peralihan-Publikasi-Statistik-Lembaga-Pembiayaan.aspx").text
i = t.find("Peralihan"); body = bersih(re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S))
j = body.find("PENGUMUMAN"); print("LP:", body[j:j+1200]); print("LP links:", [h for h in re.findall(r'href="(https?://[^"]+)"', t) if "ojk.go.id/id" not in h][:15])
t = g("https://ojk.go.id/id/kanal/perbankan/data-dan-statistik/statistik-perbankan-indonesia/Pages/Statistik-Perbankan-Indonesia---Juni-2025.aspx").text
print("SPI files:", [h for h in re.findall(r'href="([^"]+)"', t) if re.search(r"\.(xlsx?|pdf|zip)", h, re.I)])
import fitz
pdf = g("https://migas.esdm.go.id/cms/uploads/informasi-publik/DATA%20ICP/ICP%202026/Kepmen_ICP_Bulan_November_2026.pdf").content
doc = fitz.open(stream=pdf, filetype="pdf"); print("ICP halaman", len(doc))
for p in doc: 
    tx = p.get_text(); k = [l for l in tx.splitlines() if re.search(r"rata|ICP|SLC|Minas", l, re.I)]
    print("ICP:", k[:15])
from sumber import tv
for s in ["SGX:NZWMP1!", "SGX:WMP1!", "NZX:WMP1!", "SGX:GDT1!", "CME:DY1!", "CME:GNF1!"]:
    try: d = tv(s); k = sorted(d); print("TV", s, len(d), k[0], k[-1], d[k[-1]])
    except Exception as e: print("TV", s, "X", str(e)[:80])
