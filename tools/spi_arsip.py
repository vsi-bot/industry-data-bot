"""Sekali pakai: baca arsip Excel Statistik Perbankan Indonesia (edisi Desember) dari portal OJK untuk riwayat
sebelum portal data (Jan 2023). Jalankan: python tools/spi_arsip.py 2017. Satu edisi memuat 1-3 tahun data bulanan.
Hasil dicetak sebagai JSON {seri: {periode: Rp miliar}}, lalu digabung ke data/spi_arsip.json."""
import io, json, re, sys, time
import python_calamine as cal, requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
B = "https://data.ojk.go.id/SJKPublic"
BLN = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "mei": 5, "may": 5, "jun": 6, "jul": 7, "agt": 8, "agu": 8, "ags": 8, "aug": 8,
       "sep": 9, "okt": 10, "oct": 10, "nov": 11, "des": 12, "dec": 12}


def bulan(c):
    return BLN.get(c.strip()[:3].lower()) if isinstance(c, str) and len(c.strip()) <= 12 else None


def tabel_pertama(ws, edisi):
    """[(label, {periode: nilai})] dari tabel bulanan pertama; blok Jan-Des terakhir = tahun edisi."""
    kol, out = None, []
    for r in ws.to_python(skip_empty_area=False)[:160]:
        b = [(i, bulan(c)) for i, c in enumerate(r) if bulan(c)]
        if len(b) >= 11:
            if kol:
                break
            m = [x for _, x in b]
            blok = [n for n in range(len(b) - 11) if m[n:n + 12] == list(range(1, 13))]
            kol = {i: f"{edisi - (len(blok) - 1 - k)}-{mm:02d}" for k, n in enumerate(blok) for i, mm in b[n:n + 12]}
            continue
        if not kol:
            continue
        label = re.sub(r"\s+", " ", " ".join(c for c in r[:min(kol)] if isinstance(c, str))).strip()
        v = {p: round(float(r[i]), 1) for i, p in kol.items() if i < len(r) and isinstance(r[i], (int, float)) and r[i]}
        if label and v:
            out.append((label, v))
    return out


def pertama(t, pola, mulai=0):
    return next((n for n in range(mulai, len(t)) if re.search(pola, t[n][0], re.I)), None)


def main():
    th = int(sys.argv[1])
    S = requests.Session()
    S.headers.update(UA)
    i = next(x["SpispsId"] for x in S.get(B + "/Master/SPISPS/GetGridData", timeout=60).json()["data"]
             if (x["PeriodeTahun"], x["PeriodeBulan"]) == (th, 12) and "PDF" not in x["DisplayLabelName"])
    t0, c = time.time(), b""
    with S.get(f"{B}/Master/SPISPS/Download/{i}", timeout=90, stream=True) as r:
        for bag in r.iter_content(65536):
            c += bag
    print("ARSIP", th, len(c), "byte", round(time.time() - t0), "dtk", flush=True)
    wb, out = cal.CalamineWorkbook.from_filelike(io.BytesIO(c)), {}

    def simpan(kode, v, asal):
        if v and kode not in out:
            out[kode] = v
            k = sorted(v)
            print("ARSIP", th, kode, asal, len(k), [(p, v[p]) for p in k if p.endswith("-12")], flush=True)

    # sheet "a" (semua bank per kelompok) lebih dulu, baru versi KBMI/BUKU
    for nama in sorted(wb.sheet_names, key=lambda n: bool(re.search("kbmi|buku", n, re.I))):
        if re.search(r"bpr|lok|dati|umum|umkm|penerus|gol", nama, re.I):
            continue
        if re.search(r"keg\.?\s*usaha", nama, re.I):
            t = tabel_pertama(wb.get_sheet_by_name(nama), th)
            n = pertama(t, r"dana pihak ketiga")
            simpan("DPK", t[n][1] if n is not None else None, nama)
        elif re.search(r"kredit jp", nama, re.I):
            t = tabel_pertama(wb.get_sheet_by_name(nama), th)
            n = pertama(t, r"^total kredit")
            if n is not None:
                simpan("KREDIT", t[n][1], nama)
                m = pertama(t, r"npl", n)
                simpan("NPL_NOM", t[m][1] if m is not None and m - n <= 2 else None, nama)
        elif re.search(r"kredit lu", nama, re.I):
            t = tabel_pertama(wb.get_sheet_by_name(nama), th)
            a, b = pertama(t, r"rumah tinggal"), pertama(t, r"flat|apartemen")
            if a is not None and b is not None:
                simpan("KPR", {p: round(x + t[b][1].get(p, 0), 1) for p, x in t[a][1].items()}, nama)
    print("HASIL|" + json.dumps(out), flush=True)


main()
