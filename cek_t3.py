import requests, re, html, io
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
def bersih(x): return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x))).strip()
g = lambda u, **k: requests.get(u, headers=UA, timeout=40, **k)
for nama, u in [("JDIH ESDM", "https://jdih.esdm.go.id/"), ("JDIH ESDM cari", "https://jdih.esdm.go.id/peraturan"),
                ("JDIH Kemenkeu", "https://jdih.kemenkeu.go.id/"), ("JDIH Kemenkeu api", "https://jdih.kemenkeu.go.id/api/peraturan?page=1"),
                ("Peraturan BPK", "https://peraturan.bpk.go.id/Search?keywords=batubara"), ("peraturan.go.id", "https://peraturan.go.id/"),
                ("JDIH Kemnaker", "https://jdih.kemnaker.go.id/"), ("JDIH Kemenkes", "https://jdih.kemkes.go.id/"),
                ("JDIH BPDPKS", "https://www.bpdp.or.id/"), ("JDIH N", "https://jdihn.go.id/"), ("ESDM berita", "https://www.esdm.go.id/id/media-center/arsip-berita"),
                ("Minerba", "https://www.minerba.esdm.go.id/harga_acuan")]:
    try:
        r = g(u); t = r.text
        judul = re.findall(r"(?:Peraturan|Keputusan|PMK|Permen|Kepmen)[^<]{10,140}", t)[:4]
        print(f"=== {nama} {r.status_code} {len(t)} {r.url[:80]} | api: {re.findall(r'[\"\x27](/?api/[^\"\x27]+)', t)[:4]}")
        print("   ", [bersih(x)[:120] for x in judul])
        if r.status_code == 200 and len(t) < 3000: print("   ", bersih(t)[:300])
    except Exception as e:
        print(f"=== {nama} ERR {type(e).__name__} {str(e)[:100]}")
# OCR ICP
import fitz, pytesseract
from PIL import Image
pdf = g("https://migas.esdm.go.id/cms/uploads/informasi-publik/DATA%20ICP/ICP%202026/Kepmen_ICP_Bulan_November_2026.pdf").content
doc = fitz.open(stream=pdf, filetype="pdf")
for i, p in enumerate(doc):
    img = Image.open(io.BytesIO(p.get_pixmap(dpi=200).tobytes("png")))
    tx = pytesseract.image_to_string(img, lang="ind+eng")
    k = [l for l in tx.splitlines() if re.search(r"rata|ICP|SLC|Minas|US\$|USD|per barel", l, re.I)]
    print("OCR hal", i + 1, k[:12])
