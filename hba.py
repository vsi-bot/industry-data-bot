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


def _posisi(img):
    """Baca tabel berdasarkan posisi kata: angka di kolom Nilai dipasangkan dengan label baris terdekat secara vertikal."""
    import pytesseract
    d = pytesseract.image_to_data(img, lang="ind+eng", config="--psm 11", output_type=pytesseract.Output.DICT)
    w = [(d["text"][i].strip(), d["left"][i], d["top"][i] + d["height"][i] / 2) for i in range(len(d["text"])) if d["text"][i].strip()]
    lebar = img.size[0]
    angka = [(t.rstrip("|"), x, y) for t, x, y in w if re.fullmatch(r"\d{1,2}(?:\.\d{3})?,\d{2}\|?", t)]
    nilai = {}
    for i, (t, x, y) in enumerate(w):
        kunci = None
        if re.fullmatch(r"\(?[\d.,]+", t) and i + 1 < len(w) and w[i + 1][0].startswith("GAR"):
            # cari "Batubara" dan angka romawi di kiri pada baris yang sama
            kiri = [a for a, ax, ay in w if abs(ay - y) < 25 and ax < x]
            rom = next((a for a in reversed(kiri) if re.fullmatch(r"I{1,3}", a)), "")
            if any(a.startswith("Batubara") for a in kiri):
                kunci = "HBA" + (f"_{rom}" if rom else "")
        elif t == "Nikel":
            kunci = "HMA_NIKEL"
        if not kunci or kunci in nilai:
            continue
        kand = [(abs(ay - y), a) for a, ax, ay in angka if ax > x and ax - x < lebar * 0.45 and abs(ay - y) < 90]
        if kand:
            v = _angka(min(kand)[1])
            if BATAS[kunci][0] <= v <= BATAS[kunci][1]:
                nilai[kunci] = v
    return nilai


def _cek_urutan(n):
    """HBA > HBA I > HBA II > HBA III; buang nilai yang melanggar urutan (salah baca OCR)."""
    urut = [k for k in ("HBA", "HBA_I", "HBA_II", "HBA_III") if k in n]
    for a, b in zip(urut, urut[1:]):
        if n[a] <= n[b]:
            n.pop(b if b != "HBA" else a, None)
            return _cek_urutan(n)
    return n


def baca(url):
    import fitz, pytesseract
    from PIL import Image
    doc = fitz.open(stream=requests.get(url, headers=UA, timeout=90).content, filetype="pdf")
    if len(doc) < 3:
        return {}, "abstrak tanpa lampiran"
    nilai = {}
    for p in doc:
        img = Image.open(io.BytesIO(p.get_pixmap(dpi=300).tobytes("png"))).convert("L")
        teks = pytesseract.image_to_string(img, lang="ind+eng", config="--psm 6")
        if not re.search(r"GAR|Nikel", teks):
            continue
        hasil = [_parse(teks), _posisi(img), _parse(pytesseract.image_to_string(img, lang="ind+eng", config="--psm 4"))]
        for k in ("HBA", "HBA_I", "HBA_II", "HBA_III", "HMA_NIKEL"):
            vs = [h[k] for h in hasil if k in h]
            if vs and k not in nilai:
                nilai[k] = max(set(vs), key=vs.count)  # suara terbanyak antar-cara baca
    nilai = _cek_urutan(nilai)
    return nilai, ("" if nilai else "angka tidak terbaca OCR")


def ambil(cache, batas=25):
    """cache: {url: {"periode", "nomor", "nilai", "coba", "catatan"}}. Mengembalikan (cache baru, galat run ini)."""
    cache, galat, n = dict(cache), {}, 0
    for per, nomor, url in daftar():
        c = cache.get(url, {"periode": per, "nomor": nomor, "nilai": {}, "coba": 0, "catatan": ""})
        lengkap = all(k in c["nilai"] for k, _ in KOLOM) or c.get("versi") == 2 and c["coba"] >= 1
        if c.get("versi") != 2 and c["coba"]:
            c["coba"] = 0  # cara baca lama: baca ulang dengan cara baru
        if lengkap or c["catatan"] == "abstrak tanpa lampiran" or c["coba"] >= 3 or n >= batas:
            cache.setdefault(url, c)
            continue
        n += 1
        try:
            nilai, cat = baca(url)
            c["nilai"] = nilai if c.get("versi") != 2 else {**nilai, **c["nilai"]}
            c["versi"] = 2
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
            for k, v in _cek_urutan(dict(c["nilai"])).items():
                r.setdefault(k, v)
    return [[p] + [per[p].get(k, "") for k, _ in KOLOM] + [f"Kepmen ESDM {per[p]['nomor']} (OCR)", per[p]["url"], stamp] for p in sorted(per)]


def minerba_pulih():
    """Cek situs resmi minerba.esdm.go.id; True bila halaman harga acuan sudah tidak dalam perbaikan."""
    try:
        t = requests.get("https://www.minerba.esdm.go.id/harga_acuan", headers=UA, timeout=40).text
        return not re.search(r"sedang dalam perbaikan", t, re.I)
    except Exception:
        return False
