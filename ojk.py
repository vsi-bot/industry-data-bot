"""Statistik OJK dari portal data.ojk.go.id (perbankan, pembiayaan syariah, asuransi, multifinance).

Portal menyajikan tiap dataset sebagai kubus data yang dibaca lewat layanan yang sama dengan halaman Dataset-nya.
Portal mulai Jan 2023 (perbankan); riwayat sebelumnya dari arsip Excel SPI yang sudah dirangkum di data/spi_arsip.json."""
import html, json, os, re, time
import xml.etree.ElementTree as ET
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
B = "https://data.ojk.go.id/SJKPublic"
NS = {"m": "urn:schemas-microsoft-com:xml-analysis:mddataset"}
BU, SJ = "PORTALSJKCUBE_BU", "PORTALSJKCUBE"
KEY, LABEL = True, "OJK (data.ojk.go.id)"
TAB = [
    ("DPK perbankan", [("DPK", "Dana pihak ketiga (Rp triliun)"), ("DPK_YOY", "Pertumbuhan yoy (%)")]),
    ("NPL perbankan", [("NPL", "NPL gross (%)"), ("NPL_NOM", "Kredit bermasalah (Rp triliun)"), ("KREDIT", "Total kredit (Rp triliun)"),
                       ("KREDIT_YOY", "Pertumbuhan kredit yoy (%)")]),
    ("KPR", [("KPR", "KPR & KPA (Rp triliun)"), ("KPR_YOY", "Pertumbuhan yoy (%)"), ("KPR_NPL", "NPL KPR & KPA (%)"),
             ("KPR_BUNGA", "Bunga kredit rumah tinggal, rupiah (%)")]),
    ("Kredit UMKM", [("UMKM", "Kredit UMKM (Rp triliun)"), ("UMKM_YOY", "Pertumbuhan yoy (%)"), ("UMKM_NPL", "NPL UMKM (%)")]),
    ("Pembiayaan syariah", [("SYARIAH", "Pembiayaan BUS & UUS (Rp triliun)"), ("SYARIAH_YOY", "Pertumbuhan yoy (%)"), ("SYARIAH_NPF", "NPF gross BUS (%)")]),
    ("Premi asuransi umum", [("PREMI", "Premi sejak awal tahun (Rp triliun)"), ("PREMI_YOY", "Pertumbuhan yoy (%)")]),
    ("Piutang multifinance", [("MULTIFINANCE", "Piutang pembiayaan neto (Rp triliun)"), ("MULTIFINANCE_YOY", "Pertumbuhan yoy (%)"), ("MULTIFINANCE_NPF", "NPF gross (%)")]),
]
GALAT, CATATAN = {}, {}
_S = None


def _mdx(metric, katalog, kubus, ukuran, kolom):
    """{periode: {(anggota, ...): nilai}} untuk semua bulan yang ada."""
    global _S
    if _S is None:
        _S = requests.Session()
        _S.headers.update(UA)
    q = f"SELECT {{{kolom}}} ON COLUMNS, NON EMPTY [Bulan].[Bulan].[Bulan].MEMBERS ON ROWS FROM [{kubus}] WHERE ([Measures].[{ukuran}])"
    env = ('<Envelope xmlns="http://schemas.xmlsoap.org/soap/envelope/"><Body><Execute xmlns="urn:schemas-microsoft-com:xml-analysis">'
           f'<Command><Statement>{html.escape(q, quote=False)}</Statement></Command><Properties><PropertyList><Catalog>{katalog}</Catalog>'
           '<Format>Multidimensional</Format></PropertyList></Properties></Execute></Body></Envelope>')
    for coba in range(3):
        try:
            r = _S.post(B + "/datasource/", data=env.encode(), timeout=150,
                        headers={"Content-Type": "text/xml", "X-Requested-With": "XMLHttpRequest", "Referer": f"{B}/Dataset/Dataset/Dataset/{metric}"})
            r.raise_for_status()
            x = ET.fromstring(r.content)
            break
        except (requests.RequestException, ET.ParseError):
            if coba == 2:
                raise
            time.sleep(10 * (coba + 1))
    ax = [[tuple(c.text for c in t.findall(".//m:Caption", NS)) for t in a.findall(".//m:Tuple", NS)]
          for a in x.findall(".//m:Axis", NS) if a.get("name") != "SlicerAxis"]
    if len(ax) < 2 or not ax[1]:
        raise RuntimeError(f"dataset {metric} kosong: " + re.sub(r"<[^>]+>|\s+", " ", r.text)[:120])
    n, out = len(ax[0]), {}
    for c in x.findall(".//m:Cell", NS):
        v = c.find("m:Value", NS)
        if v is not None and v.text:
            o = int(c.get("CellOrdinal"))
            out.setdefault(ax[1][o // n][0], {})[ax[0][o % n]] = float(v.text)
    return {p: d for p, d in out.items() if re.fullmatch(r"20\d\d-\d\d", p)}


def _jumlah(tab, cocok):
    """Jumlahkan anggota yang cocok per periode."""
    out = {}
    for p, d in tab.items():
        v = [x for k, x in d.items() if cocok(k)]
        if v:
            out[p] = sum(v)
    return out


def _geser(p, n):
    t, b = map(int, p.split("-"))
    i = t * 12 + b - 1 + n
    return f"{i // 12}-{i % 12 + 1:02d}"


def buang_anomali(d, kode, nama):
    """Buang lonjakan satu bulan yang langsung balik (>12% dari kedua tetangga yang nyaris sama): data sumber tidak lengkap."""
    out = dict(d)
    for p, v in d.items():
        a, b = d.get(_geser(p, -1)), d.get(_geser(p, 1))
        if a and b and abs(b / a - 1) < 0.05 and min(abs(v / a - 1), abs(v / b - 1)) > 0.12:
            out.pop(p)
            CATATAN.setdefault(kode, []).append(f"{nama} {p} dikosongkan: angka portal ({v / 1e12:,.1f} T) melompat dari bulan sebelum dan sesudahnya")
    return out


def yoy(d):
    return {p: round((v / d[_geser(p, -12)] - 1) * 100, 2) for p, v in d.items() if d.get(_geser(p, -12))}


def sambung(arsip, portal):
    """Gabungkan arsip SPI (s.d. 2022) dengan portal (2023 dst.). Cakupan portal sedikit lebih luas (DPK & kredit sekitar 1%),
    jadi yoy s.d. 2023 dihitung dari arsip saja supaya pertumbuhannya tidak semu. Mengembalikan (level, yoy)."""
    level = {**{p: v for p, v in arsip.items() if p < "2023-01"}, **portal}
    for p, v in arsip.items():  # bulan yang tidak ada di portal
        if p <= "2023-12":
            level.setdefault(p, v)
    t = {p: v for p, v in yoy(arsip).items() if p <= "2023-12"}
    t.update({p: v for p, v in yoy(portal).items() if p >= "2024-01"})
    return level, t


def triliun(d):
    return {p: round(v / 1e12, 2) for p, v in d.items()}


def rasio(a, b):
    return {p: round(a[p] / b[p] * 100, 2) for p in a if b.get(p)}


def _arsip():
    f = "data/spi_arsip.json"
    a = json.load(open(f)) if os.path.exists(f) else {}
    return lambda k: {p: v * 1e9 for p, v in a.get(k, {}).items()}  # arsip dalam Rp miliar


MASALAH = ("003.", "004.", "005.")  # kurang lancar, diragukan, macet
RUMAH = ("022.", "023.")            # rumah tinggal, flat/apartemen
SEKTOR, KUAL, UMKM = "[Sektor Ekonomi].[Sektor Ekonomi].MEMBERS", "[Kualitas Kredit].[Kualitas Kredit].MEMBERS", "[Kategori UMKM].[Jenis Usaha].MEMBERS"
KRE = (340, BU, "BU_KreditdanPembiayaanEntitas", "Kredit dan Pembiayaan Entitas")


def _dpk(ar):
    d = _jumlah(_mdx(341, BU, "BU_DanaPihakKetiga", "Dana Pihak Ketiga", "[KBMI].[KBMI].MEMBERS"), lambda k: k == ("All",))
    d, t = sambung(ar("DPK"), buang_anomali(d, "DPK", "DPK"))
    return {"DPK": triliun(d), "DPK_YOY": t}


def _npl(ar):
    t = _mdx(*KRE, KUAL)
    kr, tumbuh = sambung(ar("KREDIT"), _jumlah(t, lambda k: k == ("All",)))
    ms, _ = sambung(ar("NPL_NOM"), _jumlah(t, lambda k: k[0].startswith(MASALAH)))
    return {"NPL": rasio(ms, kr), "NPL_NOM": triliun(ms), "KREDIT": triliun(kr), "KREDIT_YOY": tumbuh}


def _kpr(ar):
    t = _mdx(*KRE, f"CROSSJOIN({SEKTOR},{KUAL})")
    kr = _jumlah(t, lambda k: k[0].startswith(RUMAH) and k[1] == "All")
    ms = _jumlah(t, lambda k: k[0].startswith(RUMAH) and k[1].startswith(MASALAH))
    semua, tumbuh = sambung(ar("KPR"), kr)
    b = _mdx(1458, BU, "BU_SukuBunga_KreditdanPembiayaan", "Suku Bunga", f"CROSSJOIN({SEKTOR},[Mata Uang].[Mata Uang].MEMBERS)")
    bunga = _jumlah(b, lambda k: k[0].startswith("22.") and k[1].startswith("001."))
    return {"KPR": triliun(semua), "KPR_YOY": tumbuh, "KPR_NPL": rasio(ms, kr), "KPR_BUNGA": {p: round(v, 2) for p, v in bunga.items()}}


def _umkm(ar):
    t = _mdx(*KRE, f"CROSSJOIN({UMKM},{KUAL})")
    ini = ("001.", "002.", "003.")
    kr = _jumlah(t, lambda k: k[0].startswith(ini) and k[1] == "All")
    ms = _jumlah(t, lambda k: k[0].startswith(ini) and k[1].startswith(MASALAH))
    return {"UMKM": triliun(kr), "UMKM_YOY": yoy(kr), "UMKM_NPL": rasio(ms, kr)}


def _syariah(ar):
    t = _mdx(355, BU, "BU_Syariah_PembiayaanEntitas", "Total Pembiayaan Berdasarkan Jenis Akad", "[Kategori Bank].[Kategori Bank].MEMBERS")
    d = buang_anomali(_jumlah(t, lambda k: k == ("All",)), "SYARIAH", "Pembiayaan syariah")
    r = _mdx(351, BU, "BU_Syariah_RasioKeuangan", "Rasio Keuangan", "CROSSJOIN([Akun].[Akun].MEMBERS,[Kategori Bank].[Kategori Bank].MEMBERS)")
    npf = _jumlah(r, lambda k: k[0].startswith("003. NPF") and k[1] == "BUS")
    return {"SYARIAH": triliun(d), "SYARIAH_YOY": yoy(d), "SYARIAH_NPF": {p: round(v, 2) for p, v in npf.items()}}


def _premi(ar):
    t = _mdx(52, SJ, "Asuransi_Premi dan Klaim", "Nilai Premi dan Klaim", "CROSSJOIN([Jenis Usaha].[Jenis Usaha].MEMBERS,[Akun].[Akun].MEMBERS)")
    d = _jumlah(t, lambda k: k == ("Asuransi Umum", "Premi"))
    return {"PREMI": triliun(d), "PREMI_YOY": yoy(d)}


def _multi(ar):
    t = _mdx(441, SJ, "PP_PiutangPembiayaanNeto", "Piutang Pembiayaan Neto", "[Jenis Usaha].[Jenis Usaha].MEMBERS")
    d = buang_anomali(_jumlah(t, lambda k: k == ("All",)), "MULTIFINANCE", "Piutang multifinance")
    r = _mdx(69, SJ, "PP_Kinerja Entitas", "Rasio Keuangan", "[Akun].[Akun].MEMBERS")
    npf = _jumlah(r, lambda k: k[0].startswith("Non Performing Financing"))
    return {"MULTIFINANCE": triliun(d), "MULTIFINANCE_YOY": yoy(d), "MULTIFINANCE_NPF": {p: round(v, 2) for p, v in npf.items()}}


def ambil():
    GALAT.clear(); CATATAN.clear()
    ar, out = _arsip(), {}
    for (tab, isi), fn in zip(TAB, (_dpk, _npl, _kpr, _umkm, _syariah, _premi, _multi)):
        try:
            d = fn(ar)
        except Exception as e:
            d = {}
            for k, _ in isi:
                GALAT[k] = f"OJK: {type(e).__name__}: {str(e)[:120]}"
        for k, judul in isi:
            out[k] = (judul, "", d.get(k, {}))
    return out
