"""industry-data-bot: isi Google Sheet "Database Industri" dari sumber gratis.

Secrets (Settings > Secrets and variables > Actions):
  INDUSTRI_SHEETS_URL    URL Web app Apps Script (apps_script/DatabaseIndustri.gs)
  INDUSTRI_SHEETS_TOKEN  TOKEN dari siapkan() di Apps Script
Tanpa keduanya bot berjalan kering: data diambil dan diringkas di log, tidak ada yang dikirim.
"""
import datetime as dt, json, os, sys, time
import requests
from sumber import AMBIL
import bps

WIB = dt.timezone(dt.timedelta(hours=7))
URL = os.getenv("INDUSTRI_SHEETS_URL", "")
TOKEN = os.getenv("INDUSTRI_SHEETS_TOKEN", "").strip().strip('"').strip("'")
if TOKEN.upper().startswith("TOKEN:"):  # kalau yang tersalin ikut tulisan "TOKEN: " dari log Apps Script
    TOKEN = TOKEN[6:].strip()
URL = URL.strip()
STATE = "data/state.json"
ULANG_HARI = 7        # tiap run, 7 hari terakhir dikirim ulang supaya bar yang belum final ikut terkoreksi
POTONG = 2000         # baris per kiriman ke Apps Script
HANYA = [k for k in os.getenv("HANYA", "").split(",") if k]


def kirim(aksi, tab, rows):
    if not URL:
        print(f"[KERING] {aksi} {tab}: {len(rows)} baris" + (f", contoh {rows[0]}" if rows else ""))
        return True
    for i in range(0, max(len(rows), 1), POTONG):
        bag = rows[i:i + POTONG]
        for coba in range(3):
            try:
                r = requests.post(URL, json={"token": TOKEN, "aksi": aksi, "tab": tab, "rows": bag}, timeout=300)
                j = r.json()
                if j.get("ok"):
                    print(f"[SHEETS] {aksi} {tab} {i + len(bag)}/{len(rows)}: {j}")
                    break
                print(f"[SHEETS] ditolak: {j}")
                if j.get("error") == "token":
                    print(f"[SHEETS] TOKEN tidak cocok dengan Apps Script (panjang token di secret: {len(TOKEN)} karakter, seharusnya 32)")
                    sys.exit(1)
                return False
            except Exception as e:
                print(f"[SHEETS] gagal ({coba + 1}/3): {type(e).__name__}: {str(e)[:150]}")
                time.sleep(10 * (coba + 1))
        else:
            return False
        if aksi == "ganti":
            break
    return True


def main():
    katalog = json.load(open("config/katalog.json", encoding="utf-8"))
    seri = {k: v for k, v in json.load(open("config/seri.json", encoding="utf-8")).items() if not k.startswith("_")}
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    now = dt.datetime.now(WIB)
    stamp = now.strftime("%Y-%m-%d %H:%M WIB")
    gagal = {}

    for kode, s in seri.items():
        if HANYA and kode not in HANYA:
            continue
        data, dipakai, alasan = None, None, []
        for jenis, simbol in s["sumber"]:
            try:
                d = AMBIL[jenis](simbol)
                if len(d) < 5:
                    raise RuntimeError(f"hanya {len(d)} titik data")
                data, dipakai = d, f"{jenis} {simbol}"
                break
            except Exception as e:
                alasan.append(f"{jenis} {simbol}: {type(e).__name__}: {str(e)[:120]}")
        if not data:
            gagal[kode] = "; ".join(alasan)
            print(f"[GAGAL] {kode}: {gagal[kode]}")
            continue
        tgl = sorted(data)
        lama = st.get(kode, {})
        batas = ""
        if lama.get("terakhir") and lama.get("sumber") == dipakai:
            batas = (dt.date.fromisoformat(lama["terakhir"]) - dt.timedelta(days=ULANG_HARI)).isoformat()
        rows = [[t, kode, s["nama"], data[t], s["satuan"], dipakai, stamp] for t in tgl if t > batas]
        print(f"[DATA] {kode} via {dipakai}: {tgl[0]} s.d. {tgl[-1]} ({len(tgl)} titik), kirim {len(rows)}, terakhir {data[tgl[-1]]}")
        if kirim("upsert", "Komoditas Harian", rows):
            if not URL:  # run kering: jangan simpan state supaya run sungguhan tetap mengisi riwayat penuh
                st[kode] = {"sumber": dipakai, "sejak": tgl[0], "terakhir": tgl[-1], "nilai": data[tgl[-1]], "dicek": stamp}
                continue
            st[kode] = {"sumber": dipakai, "sejak": tgl[0], "terakhir": tgl[-1], "nilai": data[tgl[-1]], "dicek": stamp}
            json.dump(st, open(STATE, "w"), indent=1, sort_keys=True)
        else:
            gagal[kode] = "data terambil tetapi gagal ditulis ke Sheet"

    # Data BPS (kuartalan/bulanan/semesteran) ke tab Industri Bulanan; jumlahnya kecil jadi dikirim utuh tiap run
    if bps.KEY and not HANYA:
        try:
            for kode, (nama, satuan, d) in bps.ambil().items():
                if not d:
                    gagal[kode] = "BPS tidak mengembalikan data"
                    continue
                p = sorted(d)
                print(f"[DATA] {kode} via BPS: {p[0]} s.d. {p[-1]} ({len(p)} periode), terakhir {d[p[-1]]}")
                rows = [[x, kode, nama, d[x], satuan, "BPS WebAPI", stamp] for x in p]
                if kirim("upsert", "Industri Bulanan", rows):
                    st[kode] = {"sumber": "BPS WebAPI", "sejak": p[0], "terakhir": p[-1], "nilai": d[p[-1]], "dicek": stamp}
                else:
                    gagal[kode] = "data terambil tetapi gagal ditulis ke Sheet"
            if URL:
                json.dump(st, open(STATE, "w"), indent=1, sort_keys=True)
        except Exception as e:
            for kode in ("KONSUMSI_RT", "EKSPOR_BATUBARA", "TK_FORMAL", "TK_FORMAL_PERSEN"):
                gagal[kode] = f"BPS: {type(e).__name__}: {str(e)[:120]}"
            print("[GAGAL] BPS:", gagal["KONSUMSI_RT"])

    # Katalog dan Catatan Gagal ditulis ulang tiap run
    kat, catat = [], []
    for k in katalog:
        kodes = [x for x in k["kode"].split(",") if x]
        status, catatan = k["status"], k["catatan"]
        info = [st[x] for x in kodes if x in st]
        sumber_dipakai = ", ".join(sorted({i["sumber"] for i in info}))
        sejak = min((i["sejak"] for i in info), default="")
        akhir = max((i["terakhir"] for i in info), default="")
        g = [x for x in kodes if x in gagal]
        if status == "Aktif" and g and len(g) == len(kodes) and not info:
            status = "Gagal"
        basi = status == "Aktif" and k["frekuensi"] == "Harian" and akhir and akhir < (now.date() - dt.timedelta(days=14)).isoformat()
        if basi:
            catatan = (catatan + " | " if catatan else "") + f"Data terakhir {akhir}, sumber tidak memperbarui lebih dari 14 hari"
        if g:
            catatan = (catatan + " | " if catatan else "") + "Run terakhir gagal: " + "; ".join(f"{x} ({gagal[x]})" for x in g)
        kat.append([k["indikator"], k["jenis"], k["sumber_katalog"], k["frekuensi"], k["jumlah_emiten"], status,
                    k["kode"], sumber_dipakai, sejak, akhir, catatan])
        if status in ("Tidak tersedia", "Gagal") or g or basi:
            catat.append([k["indikator"], k["jenis"], catatan, stamp])
    kirim("ganti", "Katalog", kat)
    kirim("ganti", "Catatan Gagal", catat)
    ringkas = {}
    for r in kat:
        ringkas[r[5]] = ringkas.get(r[5], 0) + 1
    print("[RINGKAS]", json.dumps(ringkas, ensure_ascii=False), "| seri gagal:", ", ".join(gagal) or "-")


if __name__ == "__main__":
    sys.exit(main())
