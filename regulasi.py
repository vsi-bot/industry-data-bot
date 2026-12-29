"""Pemantau regulasi dari situs JDIH (Kemenkeu, ESDM, Kemnaker, Kemenkes) dan BPDPKS.
Peraturan baru dicocokkan dengan kategori regulasi di katalog; yang cocok dicatat di tab "Regulasi (otomatis)"."""
import html, re, time
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
TAB = "Regulasi (otomatis)"
KOLOM = ["Peraturan", "Tentang", "Kategori katalog", "Instansi", "Tahun", "Link", "Ditemukan bot"]

KATEGORI = [
    ("Insentif PPN DTP rumah", r"(pajak pertambahan nilai|PPN)[^.]{0,120}(rumah|hunian)|ditanggung pemerintah[^.]{0,80}(rumah|hunian)"),
    ("Kebijakan DMO & royalti batu bara", r"(kebutuhan dalam negeri|domestic market obligation|\bDMO\b|royalti|iuran produksi|harga jual)[^.]{0,120}(batubara|batu bara)|(batubara|batu bara)[^.]{0,120}(kebutuhan dalam negeri|royalti|harga jual|DMO)"),
    ("Harga acuan mineral & batu bara (HBA/HPM)", r"harga (mineral logam dan batubara|batubara|mineral)[^.]{0,30}acuan|harga patokan (mineral|batubara)|\bHBA\b|\bHPM\b"),
    ("Izin ekspor & kuota mineral (RKAB)", r"(ekspor|penjualan ke luar negeri|RKAB|rencana kerja dan anggaran biaya)[^.]{0,120}(mineral|nikel|bijih|konsentrat|bauksit|tembaga)|(nikel|bijih|konsentrat)[^.]{0,80}(ekspor|RKAB)"),
    ("Kuota produksi batu bara (RKAB)", r"(RKAB|rencana kerja dan anggaran biaya|produksi)[^.]{0,80}(batubara|batu bara)"),
    ("Kebijakan EBT & kapasitas panas bumi/air", r"energi baru|energi terbarukan|panas bumi|tenaga air|tenaga surya|pembangkit listrik tenaga|\bEBT\b|harga pembelian tenaga listrik"),
    ("Mandatori biodiesel (B40/B50)", r"biodiesel|bahan bakar nabati|\bB40\b|\bB50\b"),
    ("Mandatori bioetanol (E10/E20)", r"bioetanol|\betanol\b|\bE10\b|\bE20\b"),
    ("Pungutan ekspor & bea keluar CPO", r"(pungutan|bea keluar|harga referensi|tarif)[^.]{0,120}(sawit|crude palm|CPO)|(sawit|crude palm|CPO)[^.]{0,120}(pungutan|bea keluar|harga referensi)"),
    ("Tarif cukai hasil tembakau", r"cukai[^.]{0,80}(tembakau|rokok)|hasil tembakau"),
    ("Tarif & klaim JKN (INA-CBG)", r"jaminan kesehatan|INA-CBG|tarif pelayanan kesehatan|standar tarif"),
    ("Upah minimum (UMP/UMK)", r"upah minimum|pengupahan"),
]


def _sel(x):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x))).strip()


def _get(u):
    r = requests.get(u, headers=UA, timeout=45)
    r.raise_for_status()
    return r.text


def kategori(teks):
    return [k for k, pola in KATEGORI if re.search(pola, teks, re.I)]


def _kemenkeu():
    j = requests.get("https://jdih.kemenkeu.go.id/feed.json", headers=UA, timeout=45).json()
    for it in j.get("items", []):
        yield it.get("title", ""), _sel(it.get("content_html") or it.get("summary") or ""), "Kemenkeu", it.get("url", "")


def _esdm(halaman=2):
    for jenis in (175, 176, 8089, 8098):  # Permen ESDM, Kepmen ESDM, Perdirjen & Kepdirjen Minerba
        for p in range(1, halaman + 1):
            t = _get(f"https://jdih.esdm.go.id/dokumen/peraturan?DokumenSearch%5Bjenis_peraturan%5D={jenis}&per-page=50&page={p}")
            ids = re.findall(r'href="/dokumen/view\?id=(\d+)"', t)
            teks = _sel(re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S))
            judul = re.findall(r"((?:Peraturan|Keputusan|Instruksi) [A-Z][^.]{10,60}? Nomor [^ ]+(?: Tahun \d{4})? tentang .+?) Dokumen", teks)
            for i, jd in zip(dict.fromkeys(ids), judul):
                nama, _, tentang = jd.partition(" tentang ")
                yield nama.strip(), tentang.strip(), "Kementerian ESDM", f"https://jdih.esdm.go.id/dokumen/view?id={i}"
            time.sleep(0.5)


def _kemnaker():
    t = _get("https://jdih.kemnaker.go.id/peraturan")
    for u, jd, sisa in re.findall(r'href="(https://jdih.kemnaker.go.id/peraturan/detail/[^"]+)"[^>]*>(.*?)</a>(.{0,400})', t, re.S):
        tentang = re.sub(r"^(Berlaku|Dicabut|Diubah)\s+", "", _sel(sisa))[:200]
        yield _sel(jd), tentang, "Kemnaker", u


def _kemenkes():
    t = _get("https://jdih.kemkes.go.id/documents")
    for u, jd in dict.fromkeys(re.findall(r'href="(https://jdih.kemkes.go.id/documents/[^"]+)"[^>]*>\s*([^<]{15,200})<', t)):
        tentang = ""
        try:
            d = _get(u)
            m = re.search(r"tentang\s+([^<\"]{10,300})", d, re.I)
            tentang = _sel(m.group(1)) if m else ""
        except Exception:
            pass
        yield _sel(jd), tentang, "Kemenkes", u


def _bpdpks():
    t = _get("https://www.bpdp.or.id/peraturan")
    for u, jd in dict.fromkeys(re.findall(r'href="(https://www.bpdp.or.id/[^"]+)"[^>]*>\s*([^<]{20,200})<', t)):
        if re.search(r"peraturan|pungutan|tarif|keputusan", jd, re.I):
            yield _sel(jd), "", "BPDPKS", u


SUMBER = [("Kemenkeu", _kemenkeu), ("ESDM", _esdm), ("Kemnaker", _kemnaker), ("Kemenkes", _kemenkes), ("BPDPKS", _bpdpks)]


def ambil(sudah):
    """sudah: set link yang pernah dicatat. Mengembalikan (baris_baru, link_dicek, galat)."""
    baru, dicek, galat = [], set(), {}
    for nama, fn in SUMBER:
        try:
            for jd, tentang, inst, link in fn():
                if not link or link in dicek:
                    continue
                dicek.add(link)
                if link in sudah:
                    continue
                kat = kategori(f"{jd} {tentang}")
                if kat:
                    th = re.search(r"(?:Tahun |/)(20\d\d)\b", jd)
                    baru.append([jd, tentang, ", ".join(kat), inst, th.group(1) if th else "", link])
        except Exception as e:
            galat[nama] = f"{type(e).__name__}: {str(e)[:120]}"
    return baru, dicek, galat
