import requests, re, html, json
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
def bersih(x): return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x))).strip()
g = lambda u: requests.get(u, headers=UA, timeout=40)
t = g("https://jdih.kemenkeu.go.id/home").text
feeds = sorted(set(re.findall(r'href="([^"]*(?:feed|rss|atom|json)[^"]*)"', t, re.I)))
print("KMK feeds", feeds)
for f in feeds[:4]:
    u = f if f.startswith("http") else "https://jdih.kemenkeu.go.id" + f
    r = g(u); print("FEED", u, r.status_code, r.headers.get("content-type"), r.text[:900].replace("\n", " "))
t = g("https://jdih.esdm.go.id/dokumen/peraturan?DokumenSearch%5Bjenis_peraturan%5D=176").text
body = bersih(re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)); i = body.find("Tahun")
print("ESDM kepmen:", body[i:i+1500])
print("ESDM links:", [h for h in re.findall(r'href="([^"]+)"', t) if re.search(r"view|detail|dokumen/\d|download", h)][:10])
print("ESDM jenis:", re.findall(r'jenis_peraturan%5D=(\d+)">([^<]+)<', t)[:60])
t = g("https://jdih.kemkes.go.id/documents").text
for m in re.findall(r'<a[^>]*href="(https://jdih.kemkes.go.id/documents/[^"]+)"[^>]*>(.*?)</a>(.{0,400})', t, re.S)[:3]: print("KES", m[0][-60:], "|", bersih(m[1]), "|", bersih(m[2])[:200])
t = g("https://jdih.kemnaker.go.id/peraturan").text
for m in re.findall(r'href="(https://jdih.kemnaker.go.id/peraturan/detail/[^"]+)"[^>]*>(.*?)</a>(.{0,400})', t, re.S)[:3]: print("NAKER", m[0][-50:], "|", bersih(m[1]), "|", bersih(m[2])[:200])
