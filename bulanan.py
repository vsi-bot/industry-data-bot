"""Data bulanan/kuartalan/mingguan lain dari sumber gratis: seri ekonomi TradingView, indeks El Nino NOAA, dan SCFI."""
import json, os, re
import requests
from sumber import UA, tv

KEY, LABEL = True, "campuran"
TAB = [
    ("Harga properti", [("PROPERTI_YOY", "Harga properti residensial yoy (%)"), ("PROPERTI", "Indeks harga properti residensial")]),
    ("Penjualan mobil", [("MOBIL", "Penjualan mobil (unit)"), ("MOBIL_YOY", "Pertumbuhan yoy (%)")]),
    ("Realisasi PMA", [("PMA", "Realisasi PMA (Rp triliun)"), ("PMA_YOY", "Pertumbuhan yoy (%)")]),
    ("PDB konstruksi", [("PDB_KONSTRUKSI", "PDB sektor konstruksi, harga konstan (Rp triliun)"), ("PDB_KONSTRUKSI_YOY", "Pertumbuhan yoy (%)")]),
    ("Produksi minyak", [("MINYAK", "Produksi minyak mentah (ribu barel/hari)"), ("MINYAK_YOY", "Pertumbuhan yoy (%)")]),
    ("El Nino (ONI)", [("ONI", "Indeks ONI, anomali suhu laut (°C)")]),
    ("Tarif peti kemas SCFI", [("SCFI", "Shanghai Containerized Freight Index")]),
]
SUMBER = {"Harga properti": "TradingView IDHPIYY, IDHPI", "Penjualan mobil": "TradingView IDCAR", "Realisasi PMA": "TradingView IDFDI",
          "PDB konstruksi": "TradingView IDGDPC", "Produksi minyak": "TradingView IDCOP", "El Nino (ONI)": "NOAA CPC", "Tarif peti kemas SCFI": "Shanghai Shipping Exchange"}
GALAT, CATATAN = {}, {}
SCFI_FILE = "data/scfi.json"  # situs SCFI hanya menampilkan dua minggu terakhir, jadi riwayat dikumpulkan sendiri


def _seri(kode, kuartal=False, bagi=1.0, desimal=2):
    out = {}
    for t, v in tv("ECONOMICS:" + kode).items():
        th, bl = t[:4], int(t[5:7])
        out[f"{th}-Q{(bl + 2) // 3}" if kuartal else f"{th}-{bl:02d}"] = round(v / bagi, desimal)
    if len(out) < 5:
        raise RuntimeError(f"{kode}: hanya {len(out)} titik data")
    return out


def _yoy(d):
    return {p: round((v / d[q] - 1) * 100, 2) for p, v in d.items() for q in [f"{int(p[:4]) - 1}{p[4:]}"] if d.get(q)}


def _dgn_yoy(kode, sumber, **kw):
    d = _seri(sumber, **kw)
    return {kode: d, kode + "_YOY": _yoy(d)}


def _oni():
    t = requests.get("https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt", headers=UA, timeout=60).text
    tengah = {m: i for i, m in enumerate(["DJF", "JFM", "FMA", "MAM", "AMJ", "MJJ", "JJA", "JAS", "ASO", "SON", "OND", "NDJ"], 1)}
    out = {f"{th}-{tengah[s]:02d}": float(v) for s, th, v in re.findall(r"^\s*([A-Z]{3})\s+(\d{4})\s+[-\d.]+\s+(-?[\d.]+)\s*$", t, re.M) if s in tengah}
    if len(out) < 100:
        raise RuntimeError(f"NOAA: hanya {len(out)} periode terbaca")
    return {"ONI": out}


def _scfi():
    d = json.load(open(SCFI_FILE)) if os.path.exists(SCFI_FILE) else {}
    j = requests.get("https://en.sse.net.cn/currentIndex", params={"indexName": "scfi"}, timeout=60,
                     headers=dict(UA, **{"X-Requested-With": "XMLHttpRequest"})).json()["data"]
    x = next(l for l in j["lineDataList"] if l.get("dataItemTypeName") == "SCFI_T")
    d[j["lastDate"]], d[j["currentDate"]] = round(float(x["lastContent"]), 2), round(float(x["currentContent"]), 2)
    json.dump(d, open(SCFI_FILE, "w"), indent=1, sort_keys=True)
    return {"SCFI": d}


FN = [
    lambda: {"PROPERTI_YOY": _seri("IDHPIYY", kuartal=True), "PROPERTI": _seri("IDHPI", kuartal=True)},
    lambda: _dgn_yoy("MOBIL", "IDCAR", desimal=0),
    lambda: _dgn_yoy("PMA", "IDFDI", kuartal=True, bagi=1e12),
    lambda: _dgn_yoy("PDB_KONSTRUKSI", "IDGDPC", kuartal=True, bagi=1e12),
    lambda: _dgn_yoy("MINYAK", "IDCOP", bagi=1e3, desimal=1),
    _oni, _scfi,
]


def ambil():
    GALAT.clear()
    out = {}
    for (tab, isi), fn in zip(TAB, FN):
        d = {}
        for coba in range(2):
            try:
                d = fn()
                break
            except Exception as e:
                galat = f"{SUMBER[tab]}: {type(e).__name__}: {str(e)[:120]}"
        else:
            GALAT.update({k: galat for k, _ in isi})
        for k, judul in isi:
            out[k] = (judul, "", d.get(k, {}))
    return out
