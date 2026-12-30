"""HBA dan HMA dari Kepmen ESDM "Harga Mineral Logam Acuan dan Harga Batubara Acuan" di JDIH ESDM.
Situs minerba.esdm.go.id (sumber asli) sedang perbaikan, jadi angka dibaca dari lampiran Kepmen dengan OCR.
Hasil per dokumen disimpan di state supaya tiap PDF hanya dibaca sekali."""
import html, io, re
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
B = "https://jdih.esdm.go.id"
TAB = "HBA & HMA"
KOLOM = [("HBA", "HBA 6.322 GAR (USD/ton)"), ("HBA_I", "HBA I 5.300 GAR (USD/ton)"), ("HBA_II", "HBA II 4.100 GAR (USD/ton)"),
         ("HBA_III", "HBA III 3.400 GAR (USD/ton)"), ("HMA_NIKEL", "HMA nikel, dasar HPM (USD/dmt)")]
BATAS = {"HBA": (40, 450), "HBA_I": (25, 350), "HBA_II": (15, 250), "HBA_III": (10, 200), "HMA_NIKEL": (5000, 80000)}
BULAN = {b: i for i, b in enumerate(["januari", "februari", "maret", "april", "mei", "juni", "juli", "agustus",
                                      "september", "oktober", "november", "desember"], 1)}


def _sel(x):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x))).strip()


def daftar(halaman=3):
    """[(periode, nomor, url_pdf)] terbaru dulu."""
    out = []
    for p in range(1, halaman + 1):
        t = requests.get(f"{B}/dokumen/peraturan?DokumenSearch%5Bjenis_peraturan%5D=176&DokumenSearch%5Bjudul%5D="
                         f"harga+mineral+logam+dan+batubara+acuan&per-page=50&page={p}", headers=UA, timeout=45).text
        dl = re.findall(r'href="(/dokumen/download\?id=[^"]+)"', t)
        teks = _sel(re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S))
        judul = re.findall(r"Nomor (\S+) tentang Harga Mineral Logam Acuan dan Harga Batubara Acuan (?:Untuk |untuk )?(.*?) Dokumen", teks)
        for (nomor, per), u in zip(judul, dl):
            m = re.search(r"(?:Periode (Pertama|Kedua) )?Bulan (\w+) Tahun (20\d\d)", per, re.I)
            if not m or not BULAN.get(m.group(2).lower()):
                continue
            kode = f"{m.group(3)}-{BULAN[m.group(2).lower()]:02d}"
            if m.group(1):
                kode += " P1" if m.group(1).lower() == "pertama" else " P2"
            out.append((kode, nomor, B + u))
    return out


def _angka(x):
    return float(x.replace(".", "").replace(",", "."))


def _parse(teks):
    nilai = {}
    for rom, v in re.findall(r"Batubara\s*(I{0,3})\s*\|?\s*\(\s*[\d.,]+\s*GAR\s*\)\s*\|?\s*USD/ton\s*\|?\s*(\d{1,3}(?:\.\d{3})*,\d{2})", teks):
        nilai.setdefault("HBA" + (f"_{rom}" if rom else ""), _angka(v))
    m = re.search(r"Nikel\s*\|?\s*USD/\s?dmt\s*\|?\s*(\d{1,2}\.\d{3},\d{2})", teks)
    if m:
        nilai["HMA_NIKEL"] = _angka(m.group(1))
    return {k: v for k, v in nilai.items() if BATAS[k][0] <= v <= BATAS[k][1]}


def baca(url):
    import fitz, pytesseract
    from PIL import Image
    doc = fitz.open(stream=requests.get(url, headers=UA, timeout=90).content, filetype="pdf")
    if len(doc) < 3:
        return {}, "abstrak tanpa lampiran"
    nilai = {}
    for p in doc:
        img = Image.open(io.BytesIO(p.get_pixmap(dpi=300).tobytes("png")))
        for psm in (6, 4):
            got = _parse(pytesseract.image_to_string(img, lang="ind+eng", config=f"--psm {psm}"))
            for k, v in got.items():
                nilai.setdefault(k, v)
            if ("HBA" in got) or ("HMA_NIKEL" in got and "HBA" in nilai):
                break
    return nilai, ("" if nilai else "angka tidak terbaca OCR")


def ambil(cache, batas=20):
    """cache: {url: {"periode", "nomor", "nilai", "coba", "catatan"}}. Mengembalikan (cache baru, galat run ini)."""
    cache, galat, n = dict(cache), {}, 0
    for per, nomor, url in daftar():
        c = cache.get(url, {"periode": per, "nomor": nomor, "nilai": {}, "coba": 0, "catatan": ""})
        lengkap = "HBA" in c["nilai"] and "HMA_NIKEL" in c["nilai"]
        if lengkap or c["catatan"] == "abstrak tanpa lampiran" or c["coba"] >= 3 or n >= batas:
            cache.setdefault(url, c)
            continue
        n += 1
        try:
            nilai, cat = baca(url)
            c["nilai"].update(nilai)
            c["catatan"] = cat
        except Exception as e:
            c["catatan"] = f"{type(e).__name__}: {str(e)[:80]}"
        c["coba"] += 1
        if c["catatan"]:
            galat[per] = c["catatan"]
        cache[url] = c
    return cache, galat


def baris(cache, stamp):
    per = {}
    for url, c in cache.items():
        if c["nilai"]:
            r = per.setdefault(c["periode"], {"nomor": c["nomor"], "url": url})
            for k, v in c["nilai"].items():
                r.setdefault(k, v)
    return [[p] + [per[p].get(k, "") for k, _ in KOLOM] + [f"Kepmen ESDM {per[p]['nomor']} (OCR)", per[p]["url"], stamp] for p in sorted(per)]


def minerba_pulih():
    """Cek situs resmi minerba.esdm.go.id; True bila halaman harga acuan sudah tidak dalam perbaikan."""
    try:
        t = requests.get("https://www.minerba.esdm.go.id/harga_acuan", headers=UA, timeout=40).text
        return not re.search(r"sedang dalam perbaikan", t, re.I)
    except Exception:
        return False
