"""Data BPS lewat WebAPI (butuh secret BPS_API_KEY). Mengembalikan {kode: (nama, satuan, {periode: nilai})}."""

# tab Sheet: (nama tab, [(kode, judul kolom)])
TAB = [
    ("Konsumsi RT (PDB)", [("KONSUMSI_RT", "Pertumbuhan konsumsi rumah tangga yoy (%)")]),
    ("Ekspor batu bara", [("EKSPOR_BATUBARA", "Berat bersih ekspor batu bara (ribu ton)")]),
    ("Pekerja formal", [("TK_FORMAL", "Pekerja formal (orang)"), ("TK_FORMAL_PERSEN", "Porsi dari penduduk bekerja (%)")]),
]
import os, time, requests

B = "https://webapi.bps.go.id/v1/api"
KEY = os.getenv("BPS_API_KEY", "")


def _get(path):
    for coba in range(3):  # koneksi ke BPS kadang putus sesaat
        try:
            r = requests.get(f"{B}/{path}/key/{KEY}", timeout=60)
            r.raise_for_status()
            return r.json()
        except requests.ConnectionError:
            if coba == 2:
                raise
            time.sleep(10 * (coba + 1))


def _tahun(var):
    out, hal = {}, 1
    while True:
        d = _get(f"list/model/th/lang/ind/domain/0000/var/{var}/page/{hal}").get("data") or []
        if len(d) < 2:
            break
        out.update({int(x["th_id"]): x["th"] for x in d[1]})
        if hal >= d[0].get("pages", 1):
            break
        hal += 1
    return out


def _data(var):
    th = _tahun(var)
    if not th:
        raise RuntimeError(f"var {var}: daftar tahun kosong")
    ids, dc, tahun = sorted(th), {}, {}
    for t in ids:  # satu tahun per permintaan; gabungan tahun sering ditolak BPS (HTTP 400)
        j = None
        for coba in range(4):  # BPS kadang menolak sesaat (HTTP 400/5xx); diulang supaya riwayat tidak bolong
            try:
                j = _get(f"list/model/data/lang/ind/domain/0000/var/{var}/th/{t}")
                break
            except requests.RequestException as e:
                err = e
                time.sleep(3 * (coba + 1))
        if j is None:
            print(f"[BPS] var {var} th {t} ({th[t]}) dilewati: {err}")
            continue
        if j.get("data-availability") == "available":
            dc.update(j.get("datacontent") or {})
            tahun.update({int(x["val"]): x["label"] for x in j.get("tahun", [])})
    if not dc:
        raise RuntimeError(f"var {var}: data kosong")
    return dc, tahun


def ambil():
    out = {}
    # Konsumsi rumah tangga (PDB pengeluaran, seri 2010), pertumbuhan yoy per kuartal
    dc, th = _data(108)
    kons = {}
    for t, thn in th.items():
        for q, tq in enumerate([31, 32, 33, 34], 1):
            v = dc.get(f"1001085{t}{tq}")
            if v is not None:
                kons[f"{thn}-Q{q}"] = v
    out["KONSUMSI_RT"] = ("Pertumbuhan konsumsi rumah tangga (PDB, yoy)", "%", kons)
    # Berat bersih ekspor batu bara bulanan
    dc, th = _data(2324)
    bb = {}
    for t, thn in th.items():
        for m in range(1, 13):
            v = dc.get(f"123240{t}{m}")
            if v is not None:
                bb[f"{thn}-{m:02d}"] = v
    out["EKSPOR_BATUBARA"] = ("Volume ekspor batu bara (berat bersih)", "ribu ton", bb)
    # Pekerja formal Sakernas = berusaha dibantu buruh tetap + buruh/karyawan/pegawai, total pendidikan
    dc, th = _data(1126)
    org, pct = {}, {}
    for t, thn in th.items():
        for tb, bln in [(189, "02"), (190, "08")]:
            a, b, tot = (dc.get(f"{v}1126633{t}{tb}") for v in (3, 4, 9))
            if a is not None and b is not None:
                org[f"{thn}-{bln}"] = a + b
                if tot:
                    pct[f"{thn}-{bln}"] = round((a + b) / tot * 100, 2)
    out["TK_FORMAL"] = ("Pekerja formal (Sakernas)", "orang", org)
    out["TK_FORMAL_PERSEN"] = ("Porsi pekerja formal terhadap penduduk bekerja", "%", pct)
    return out
