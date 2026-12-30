import requests, re, html, io
import fitz, pytesseract
from PIL import Image
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
def bersih(x): return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x))).strip()
B = "https://jdih.esdm.go.id"
t = requests.get(B + "/dokumen/peraturan?DokumenSearch%5Bjenis_peraturan%5D=176&DokumenSearch%5Bjudul%5D=harga+mineral+logam+dan+batubara+acuan&per-page=50", headers=UA, timeout=40).text
txt = bersih(re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S))
i = txt.find("Ditampilkan"); print("LIST", txt[i:i+1500])
dl = re.findall(r'href="(/dokumen/download\?id=[^"]+)"', t); print("DL", dl[:12])
for d in [dl[0], dl[5], dl[20], dl[40]]:
    pdf = requests.get(B + d, headers=UA, timeout=90).content
    doc = fitz.open(stream=pdf, filetype="pdf"); print("=== PDF", d, len(doc), "halaman")
    for k, p in enumerate(doc, 1):
        img = Image.open(io.BytesIO(p.get_pixmap(dpi=300).tobytes("png")))
        for psm in (4, 6):
            tx = pytesseract.image_to_string(img, lang="ind+eng", config=f"--psm {psm}")
            ls = [l.strip() for l in tx.splitlines() if re.search(r"(Batubara|Nikel)\b.*(GAR|USD|\d)", l)]
            if ls: print(f"   hal {k} psm{psm} |", ls[:8])
