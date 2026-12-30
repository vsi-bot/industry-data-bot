"""Sekali pakai: baca arsip Excel Statistik Perbankan Indonesia (edisi Desember) dari portal OJK
untuk riwayat sebelum portal data (Jan 2023). Hasil dicetak sebagai JSON, disimpan di data/spi_arsip.json. Satuan Rp miliar."""
import io, json, re, time
import sys
import python_calamine as cal, requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
B = "https://data.ojk.go.id/SJKPublic"
BLN = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "mei": 5, "may": 5, "jun": 6, "jul": 7, "agt": 8, "agu": 8, "ags": 8, "aug": 8,
       "sep": 9, "okt": 10, "oct": 10, "nov": 11, "des": 12, "dec": 12}


def bulan(c):
    return BLN.get(c.strip()[:3].lower()) if isinstance(c, str) and len(c.strip()) <= 10 else None


def baris(ws):
    """[(label, {bulan: nilai}, nomor tabel)]: hanya kolom Jan-Des yang berurutan (tahun edisi)."""
    kol, tabel, out = {}, 0, []
    for r in ws.to_python(skip_empty_area=False)[:140]:
        r = [None if c == "" else c for c in r[:32]]
        b = [(i, bulan(c)) for i, c in enumerate(r) if bulan(c)]
        if len(b) >= 11:
            awal = next((n for n, (i, m) in enumerate(b) if m == 1), None)
            kol = {m: i for i, m in b[awal:awal + 12]} if awal is not None else {}
            tabel += 1
            continue
        if not kol:
            continue
        label = " ".join(str(c) for c in r[:min(kol.values())] if isinstance(c, str)).strip()
        v = {m: float(r[i]) for m, i in kol.items() if isinstance(r[i], (int, float))}
        if label and v:
            out.append((re.sub(r"\s+", " ", label), v, tabel))
    return out


def main():
    S = requests.Session()
    S.headers.update(UA)
    idx = {}
    for x in S.get(B + "/Master/SPISPS/GetGridData", timeout=60).json()["data"]:
        if "PDF" not in x["DisplayLabelName"] and "Perbankan Indonesia" in x["DisplayLabelName"]:
            idx.setdefault((x["PeriodeTahun"], x["PeriodeBulan"]), x["SpispsId"])
    out = {}
    for th in [int(sys.argv[1])]:
        if (th, 12) not in idx:
            print("ARSIP tidak ada", th); continue
        t0, c = time.time(), b""
        print("ARSIP unduh", th, flush=True)
        with S.get(f"{B}/Master/SPISPS/Download/{idx[(th, 12)]}", timeout=60, stream=True) as r:
            for bag in r.iter_content(65536):
                c += bag
                if time.time() - t0 > 480:
                    break
        print("ARSIP", th, len(c), round(time.time() - t0), "dtk", r.headers.get("content-disposition", "")[-40:], flush=True)
        try:
            wb = cal.CalamineWorkbook.from_filelike(io.BytesIO(c))
        except Exception as e:
            print("ARSIP bukan xlsx", th, c[:4], str(e)[:60]); continue
        print("ARSIP", th, len(wb.sheet_names), [n for n in wb.sheet_names if re.search(r"keg|kredit|umkm", n, re.I)], flush=True)
        for judul in wb.sheet_names:
            if not re.search(r"keg|kredit|umkm|jp|kinerja", judul, re.I) or re.search(r"bpr|lok|dati", judul, re.I):
                continue
            ws = wb.get_sheet_by_name(judul)
            for label, v, tb in baris(ws):
                if tb <= 1 and re.search(r"dana pihak ketiga|npl|pihak ketiga|rumah tinggal|apartemen|umkm|total|jumlah", label, re.I) and len(v) >= 11:
                    print("ARSIPROW", th, judul, "|", label[:70], "|", round(v.get(1, 0)), round(v.get(6, 0)), round(v.get(12, 0)), flush=True)
                    out.setdefault(str(th), []).append([judul, label[:90], v])
    json.dump(out, open("/tmp/spi.json", "w"))


main()
