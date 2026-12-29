import requests, re, html, json
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
def bersih(x): return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x))).strip()
g = lambda u: requests.get(u, headers=UA, timeout=40)
def links(nama, u, pola, n=12):
    try:
        r = g(u); t = r.text
        print(f"=== {nama} {r.status_code} {len(t)} {r.url[:100]}")
        k = 0
        for h, x in re.findall(r'href="([^"]+)"[^>]*>(.*?)</a>', t, re.S):
            x = bersih(x)
            if re.search(pola, h + " " + x, re.I) and len(x) > 15:
                print("   L", h[:110], "|", x[:150]); k += 1
                if k >= n: break
        if k == 0: print("   T", bersih(re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S))[:600])
        return t
    except Exception as e:
        print(f"=== {nama} ERR {e}")
        return ""
t = links("Kemenkeu search", "https://jdih.kemenkeu.go.id/search?bentuk=Peraturan+Menteri&order=desc", r"detail|dok|peraturan")
print("   next data:", re.findall(r'(?:Judul|judul|title)\\?"\s*:\s*\\?"([^"\\]{20,150})', t)[:8], re.findall(r'/dok/[^"\\ ]+', t)[:8])
links("Kemenkeu dok", "https://jdih.kemenkeu.go.id/search?keyword=cukai&order=desc", r"/dok/|detail")
t = links("ESDM home", "https://jdih.esdm.go.id/", r"peraturan|detail|view|dokumen")
for u in ["https://jdih.esdm.go.id/index.php/web/result", "https://jdih.esdm.go.id/dokumen", "https://jdih.esdm.go.id/index.php/web/search?keyword=batubara"]:
    links("ESDM " + u[-30:], u, r"peraturan|detail|view|dokumen|lihat")
links("BPDPKS", "https://www.bpdp.or.id/peraturan", r"peraturan|pungutan|tarif")
links("Kemnaker", "https://jdih.kemnaker.go.id/peraturan", r"peraturan|detail|upah")
links("Kemenkes", "https://jdih.kemkes.go.id/documents", r"documents/|detail|peraturan")
