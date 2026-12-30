"""Distribusi sepeda motor bulanan dari situs AISI (tabel per tahun sejak 2021)."""
import re, html
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
KEY = True
TAB = [("Penjualan sepeda motor", [("MOTOR_DOMESTIK", "Distribusi domestik (unit)"), ("MOTOR_EKSPOR_CBU", "Ekspor CBU (unit)"),
                                  ("MOTOR_EKSPOR_CKD", "Ekspor CKD (set)")])]
BULAN = {"JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "MEI": 5, "JUN": 6, "JUL": 7, "AUG": 8, "AGU": 8, "AGT": 8,
         "SEP": 9, "OCT": 10, "OKT": 10, "NOV": 11, "DEC": 12, "DES": 12}


def _sel(x):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x))).strip()


def _angka(x):
    x = x.replace(".", "").replace(",", "").strip()
    return int(x) if x.isdigit() else None


def ambil():
    for coba in range(3):  # situs AISI kadang lambat/putus; diulang sebelum dianggap gagal
        try:
            t = requests.get("https://www.aisi.or.id/statistic/", headers=UA, timeout=60).text
            if "Year 20" in t:
                break
        except requests.RequestException:
            t = ""
        __import__("time").sleep(15 * (coba + 1))
    dom, cbu, ckd = {}, {}, {}
    for m in re.finditer(r"<table.*?</table>", t, re.S):
        th = re.search(r"Year\s+(20\d\d)\s*$", _sel(t[max(0, m.start() - 400):m.start()]))
        if not th:
            continue  # tab rentang tahun lama (format tahunan) dilewati
        tahun = th.group(1)
        baris = [[_sel(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, re.S)] for tr in re.findall(r"<tr.*?</tr>", m.group(0), re.S)]
        kepala = [x.lower() for x in baris[0]] if baris else []
        for r in baris[1:]:
            b = BULAN.get(r[0][:3].upper()) if r else None
            if not b:
                continue
            per = f"{tahun}-{b:02d}"
            for kol, wadah in (("domestic", dom), ("export cbu", cbu), ("export ckd", ckd)):
                if kol in kepala:
                    v = _angka(r[kepala.index(kol)])
                    if v is not None:
                        wadah[per] = v
            if "export" in kepala and "export cbu" not in kepala:  # format 2024 ke bawah: satu kolom ekspor
                v = _angka(r[kepala.index("export")])
                if v is not None:
                    cbu[per] = v
    return {"MOTOR_DOMESTIK": ("Distribusi domestik sepeda motor", "unit", dom),
            "MOTOR_EKSPOR_CBU": ("Ekspor sepeda motor CBU", "unit", cbu),
            "MOTOR_EKSPOR_CKD": ("Ekspor sepeda motor CKD", "set", ckd)}
