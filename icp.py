"""ICP (harga rata-rata minyak mentah Indonesia) dari Kepmen ESDM bulanan di migas.esdm.go.id.
PDF-nya hasil pindai, jadi dibaca dengan OCR (tesseract). Bulan yang sudah terbaca disimpan di state."""
import html, io, re
from urllib.parse import unquote
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
TAB = [("ICP", [("ICP", "ICP rata-rata (USD/barel)")])]
BULAN = {b: i for i, b in enumerate(["januari", "februari", "maret", "april", "mei", "juni", "juli", "agustus",
                                      "september", "oktober", "november", "desember"], 1)}


def daftar():
    t = requests.get("https://migas.esdm.go.id/post/harga-minyak-mentah", headers=UA, timeout=60).text
    out = {}
    for u, lbl in re.findall(r'href="([^"]+\.pdf)"[^>]*>\s*([A-Za-z]+)\s*<', t):
        b = BULAN.get(lbl.strip().lower())
        th = re.findall(r"(?<!\d)(20[0-3]\d)(?!\d)", unquote(html.unescape(u)))
        if b and th:
            out.setdefault(f"{th[-1]}-{b:02d}", unquote(html.unescape(u)).replace(" ", "%20"))
    return out


def baca(url):
    import fitz, pytesseract
    from PIL import Image
    pdf = requests.get(url, headers=UA, timeout=90).content
    doc = fitz.open(stream=pdf, filetype="pdf")
    for p in list(doc)[:6]:
        teks = p.get_text() or ""
        if "rata" not in teks.lower():
            teks = pytesseract.image_to_string(Image.open(io.BytesIO(p.get_pixmap(dpi=200).tobytes("png"))), lang="ind+eng")
        teks = re.sub(r"\s+", " ", teks)
        m = re.search(r"rata[- ]?rata\s+Minyak Mentah Indonesia\s+untuk\s+bulan\s+([A-Za-z]+)\s+(20\d\d).{0,60}?US\s?\$\s?([\d.,]+)\s*/?\s*bar+el", teks, re.I)
        if m:
            b = BULAN.get(m.group(1).lower())
            v = m.group(3).rstrip(".,")
            v = float(v.replace(".", "").replace(",", ".")) if "," in v else float(v)
            return (f"{m.group(2)}-{b:02d}" if b else None), v
    return None, None


def ambil(cache, batas=100):
    """cache: {periode: nilai} dari state. Hanya bulan baru yang di-OCR (maks `batas` per run)."""
    data, galat, n = dict(cache), {}, 0
    for per, url in sorted(daftar().items()):
        if per in data or n >= batas:
            continue
        n += 1
        try:
            per_pdf, v = baca(url)
            if v and 10 < v < 300:
                data[per_pdf or per] = v
            else:
                galat[per] = "angka ICP tidak terbaca"
        except Exception as e:
            galat[per] = f"{type(e).__name__}: {str(e)[:80]}"
    return data, galat
