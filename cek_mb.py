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
for d in dl[:2]:
    pdf = requests.get(B + d, headers=UA, timeout=90).content
    doc = fitz.open(stream=pdf, filetype="pdf"); print("=== PDF", d, len(doc), "halaman")
    for k, p in enumerate(list(doc)[:8]):
        tx = p.get_text()
        mode = "teks"
        if len(tx.strip()) < 50:
            tx = pytesseract.image_to_string(Image.open(io.BytesIO(p.get_pixmap(dpi=200).tobytes("png"))), lang="ind+eng"); mode = "ocr"
        tx = re.sub(r"\s+", " ", tx)
        for m in re.finditer(r"(HBA|Nikel|Batubara Acuan|kalori|GAR|nickel)", tx):
            print(f"   hal {k+1} {mode} |", tx[max(0, m.start()-60):m.start()+160])
            break
