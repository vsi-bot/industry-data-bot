"""industry-data-bot: isi Google Sheet "Database Industri" dari sumber gratis, satu tab per indikator.

Secrets (Settings > Secrets and variables > Actions):
  INDUSTRI_SHEETS_URL    URL Web app Apps Script (apps_script/DatabaseIndustri.gs)
  INDUSTRI_SHEETS_TOKEN  TOKEN dari siapkan() di Apps Script
  BPS_API_KEY            key WebAPI BPS (opsional)
Tanpa URL/TOKEN bot berjalan kering: data diambil dan diringkas di log, tidak ada yang dikirim.
"""
import datetime as dt, json, os, sys, time
import requests
from sumber import AMBIL
import bps, aisi, icp, regulasi, hba, ojk, bulanan

WIB = dt.timezone(dt.timedelta(hours=7))
URL = os.getenv("INDUSTRI_SHEETS_URL", "").strip()
TOKEN = os.getenv("INDUSTRI_SHEETS_TOKEN", "").strip().strip('"').strip("'")
if TOKEN.upper().startswith("TOKEN:"):  # kalau yang tersalin ikut tulisan "TOKEN: " dari log Apps Script
    TOKEN = TOKEN[6:].strip()
STATE = "data/state.json"
ULANG_HARI = 7        # tiap run, 7 hari terakhir dikirim ulang supaya bar yang belum final ikut terkoreksi
HANYA = [k for k in os.getenv("HANYA", "").split(",") if k]
FORMAT = 2            # 2 = satu tab per indikator; state lama (format 1) memicu tulis ulang penuh


def post(payload):
    if not URL:
        rows = payload.get("rows") or []
        print(f"[KERING] {payload['aksi']} {payload.get('tab', '')}: {len(rows)} baris" + (f", contoh {rows[0]}" if rows else ""))
        return {"ok": True}
    for coba in range(3):
        try:
            j = requests.post(URL, json=dict(payload, token=TOKEN), timeout=300).json()
            if j.get("error") == "token":
                print(f"[SHEETS] TOKEN tidak cocok dengan Apps Script (panjang token di secret: {len(TOKEN)} karakter, seharusnya 32)")
                sys.exit(1)
            if not j.get("ok"):
                print(f"[SHEETS] ditolak: {j} (Apps Script versi lama? perbarui deployment)")
            return j
        except Exception as e:
            print(f"[SHEETS] gagal ({coba + 1}/3): {type(e).__name__}: {str(e)[:150]}")
            time.sleep(10 * (coba + 1))
    return {"ok": False}


def tulis_tab(tab, kolom, rows, ganti):
    """rows: [kunci, nilai..., sumber, diperbarui] berurutan naik."""
    j = post({"aksi": "seri", "tab": tab, "kolom": kolom, "rows": rows, "ganti": ganti})
    if j.get("ok"):
        print(f"[SHEETS] {tab}: {j}")
    return bool(j.get("ok"))


def main():
    katalog = json.load(open("config/katalog.json", encoding="utf-8"))
    seri = {k: v for k, v in json.load(open("config/seri.json", encoding="utf-8")).items() if not k.startswith("_")}
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    now = dt.datetime.now(WIB)
    stamp = now.strftime("%Y-%m-%d %H:%M WIB")
    gagal, urutan, tab_kode = {}, [], {}

    def simpan():
        if URL:
            json.dump(st, open(STATE, "w"), indent=1, sort_keys=True)

    # 1. Seri harian
    for kode, s in seri.items():
        tab_kode[kode] = s["tab"]
        urutan.append(s["tab"])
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
        ganti = not (lama.get("format") == FORMAT and lama.get("sumber") == dipakai and lama.get("terakhir"))
        batas = "" if ganti else (dt.date.fromisoformat(lama["terakhir"]) - dt.timedelta(days=ULANG_HARI)).isoformat()
        rows = [[t, data[t], dipakai, stamp] for t in tgl if t > batas]
        print(f"[DATA] {kode} via {dipakai}: {tgl[0]} s.d. {tgl[-1]} ({len(tgl)} titik), kirim {len(rows)}{' (tulis ulang)' if ganti else ''}, terakhir {data[tgl[-1]]}")
        kolom = ["Tanggal", f"{s['nama']} ({s['satuan']})", "Sumber", "Diperbarui"]
        if tulis_tab(s["tab"], kolom, rows, ganti):
            st[kode] = {"format": FORMAT, "tab": s["tab"], "sumber": dipakai, "sejak": tgl[0], "terakhir": tgl[-1], "nilai": data[tgl[-1]], "dicek": stamp}
            simpan()
        else:
            gagal[kode] = "data terambil tetapi gagal ditulis ke Sheet"

    # 2. Data bulanan/kuartalan (BPS, AISI, OJK, TradingView, NOAA, SCFI): kecil, dikirim utuh tiap run
    for mod, label_mod in ((ojk, ojk.LABEL), (bulanan, bulanan.LABEL), (bps, "BPS WebAPI"), (aisi, "AISI")):
      for tab, isi in mod.TAB:
        urutan.append(tab)
        for kode, _ in isi:
            tab_kode[kode] = tab
      if mod.KEY and not HANYA:
        try:
            hasil = mod.ambil()
            galat_mod = getattr(mod, "GALAT", {})
            for tab, isi in mod.TAB:
                label = getattr(mod, "SUMBER", {}).get(tab, label_mod)
                kodes = [k for k, _ in isi]
                periode = sorted(set().union(*[hasil[k][2] for k in kodes]))
                if not periode:
                    for k in kodes:
                        gagal[k] = galat_mod.get(k) or f"{label} tidak mengembalikan data"
                    print(f"[GAGAL] {tab}: {gagal[kodes[0]]}")
                    continue
                rows = [[p] + [hasil[k][2].get(p, "") for k in kodes] + [label, stamp] for p in periode]
                print(f"[DATA] {tab} via {label}: {periode[0]} s.d. {periode[-1]} ({len(periode)} periode), terakhir {rows[-1][1:-2]}")
                if tulis_tab(tab, ["Periode"] + [j for _, j in isi] + ["Sumber", "Diperbarui"], rows, True):
                    for k in kodes:
                        d = hasil[k][2]
                        p = sorted(d)
                        if p:
                            st[k] = {"format": FORMAT, "tab": tab, "sumber": label, "sejak": p[0], "terakhir": p[-1], "nilai": d[p[-1]], "dicek": stamp}
                    simpan()
                else:
                    for k in kodes:
                        gagal[k] = "data terambil tetapi gagal ditulis ke Sheet"
        except Exception as e:
            for tab, isi in mod.TAB:
                for k, _ in isi:
                    gagal[k] = f"{label_mod}: {type(e).__name__}: {str(e)[:120]}"
            print(f"[GAGAL] {label_mod}:", e)

    # 3. ICP lewat OCR Kepmen ESDM (bulan yang sudah terbaca disimpan di state)
    urutan.append("ICP")
    tab_kode["ICP"] = "ICP"
    if not HANYA:
        try:
            data, gal = icp.ambil(st.get("_icp", {}))
            for per, al in gal.items():
                print(f"[ICP] {per} gagal: {al}")
            if data:
                p = sorted(data)
                print(f"[DATA] ICP via OCR Kepmen ESDM: {p[0]} s.d. {p[-1]} ({len(p)} bulan), terakhir {data[p[-1]]}")
                rows = [[x, data[x], "Kepmen ESDM (migas.esdm.go.id), OCR", stamp] for x in p]
                if tulis_tab("ICP", ["Periode", "ICP rata-rata (USD/barel)", "Sumber", "Diperbarui"], rows, True):
                    st["_icp"] = data
                    st["ICP"] = {"format": FORMAT, "tab": "ICP", "sumber": "Kepmen ESDM (OCR)", "sejak": p[0], "terakhir": p[-1], "nilai": data[p[-1]], "dicek": stamp}
                    simpan()
            if gal and len(gal) >= 3:
                gagal["ICP"] = f"{len(gal)} bulan tidak terbaca OCR (contoh {sorted(gal)[-1]}: {gal[sorted(gal)[-1]]})"
        except Exception as e:
            gagal["ICP"] = f"{type(e).__name__}: {str(e)[:120]}"
            print("[GAGAL] ICP:", e)

    # 3b. HBA & HMA nikel dari Kepmen harga acuan (OCR), hanya dokumen yang belum terbaca
    urutan.append(hba.TAB)
    for k, _ in hba.KOLOM:
        tab_kode[k] = hba.TAB
    if not HANYA:
        try:
            cache, gal = hba.ambil(st.get("_hba", {}))
            for per, al in gal.items():
                print(f"[HBA] {per}: {al}")
            rows = hba.baris(cache, stamp)
            if rows:
                print(f"[DATA] HBA & HMA via Kepmen ESDM: {rows[0][0]} s.d. {rows[-1][0]} ({len(rows)} periode), terakhir HBA {rows[-1][1]}, nikel {rows[-1][5]}")
                if tulis_tab(hba.TAB, ["Periode"] + [j for _, j in hba.KOLOM] + ["Sumber", "Link", "Diperbarui"], rows, True):
                    st["_hba"] = cache
                    for i, (k, _) in enumerate(hba.KOLOM, 1):
                        ada = [r for r in rows if r[i] != ""]
                        if ada:
                            st[k] = {"format": FORMAT, "tab": hba.TAB, "sumber": "Kepmen ESDM (OCR)", "sejak": ada[0][0], "terakhir": ada[-1][0], "nilai": ada[-1][i], "dicek": stamp}
                    simpan()
            else:
                st["_hba"] = cache
                simpan()
                gagal["HBA"] = "belum ada angka yang terbaca dari Kepmen"
        except Exception as e:
            gagal["HBA"] = gagal["HMA_NIKEL"] = f"{type(e).__name__}: {str(e)[:120]}"
            print("[GAGAL] HBA:", e)

    # 4. Regulasi dari JDIH: hanya peraturan yang belum pernah dicatat
    urutan.append(regulasi.TAB)
    galat_reg = {}
    if not HANYA:
        sudah = set(st.get("_regulasi", []))
        baru, dicek, galat_reg = regulasi.ambil(sudah)
        for k, v in galat_reg.items():
            print(f"[GAGAL] regulasi {k}: {v}")
        print(f"[DATA] Regulasi: {len(dicek)} peraturan dicek, {len(baru)} baru cocok dengan kategori katalog")
        ok = True
        if baru:
            ok = tulis_tab(regulasi.TAB, regulasi.KOLOM, [r + [stamp] for r in baru], False)
        if ok:
            st["_regulasi"] = sorted(sudah | dicek)[-8000:]
            simpan()

    # 5. Katalog dan Catatan Gagal ditulis ulang tiap run
    kat, catat = [], []
    for k in katalog:
        kodes = [x for x in k["kode"].split(",") if x]
        status, catatan = k["status"], k["catatan"]
        info = [st[x] for x in kodes if x in st]
        tabs = ", ".join(dict.fromkeys(tab_kode.get(x, x) for x in kodes)) or (regulasi.TAB if status == "Log regulasi" else "")
        sumber_dipakai = ", ".join(sorted({i["sumber"] for i in info}))
        sejak = min((i["sejak"] for i in info), default="")
        akhir = max((i["terakhir"] for i in info), default="")
        for x in kodes:  # catatan dari pemeriksaan data, misalnya bulan yang angkanya janggal di sumber
            for c in ojk.CATATAN.get(x, []):
                catatan = (catatan + " | " if catatan else "") + c
        g = [x for x in kodes if x in gagal]
        if status == "Aktif" and g and len(g) == len(kodes) and not info:
            status = "Gagal"
        basi = status == "Aktif" and k["frekuensi"] == "Harian" and akhir and akhir < (now.date() - dt.timedelta(days=14)).isoformat()
        if basi:
            catatan = (catatan + " | " if catatan else "") + f"Data terakhir {akhir}, sumber tidak memperbarui lebih dari 14 hari"
        if g:
            catatan = (catatan + " | " if catatan else "") + "Run terakhir gagal: " + "; ".join(f"{x} ({gagal[x]})" for x in g)
        kat.append([k["indikator"], k["jenis"], k["sumber_katalog"], k["frekuensi"], k["jumlah_emiten"], status,
                    tabs, sumber_dipakai, sejak, akhir, catatan])
        if status in ("Tidak tersedia", "Gagal") or g or basi:
            catat.append([k["indikator"], k["jenis"], catatan, stamp])
    if not HANYA and hba.minerba_pulih():
        print("[INFO] minerba.esdm.go.id sudah bisa diakses lagi")
        catat.append(["Harga Batubara Acuan (HBA)", "Komoditas", "Situs minerba.esdm.go.id sudah bisa diakses lagi: sumber HBA/HMA bisa dipindah dari OCR Kepmen ke situs resmi", stamp])
    for k, v in galat_reg.items():
        catat.append([f"Pemantau regulasi: JDIH {k}", "Regulasi", f"Sumber gagal dibaca: {v}", stamp])
    post({"aksi": "ganti", "tab": "Katalog", "rows": kat})
    post({"aksi": "ganti", "tab": "Catatan Gagal", "rows": catat})
    if not HANYA:
        print("[SHEETS] rapikan:", post({"aksi": "rapikan", "urutan": urutan}))
    ringkas = {}
    for r in kat:
        ringkas[r[5]] = ringkas.get(r[5], 0) + 1
    print("[RINGKAS]", json.dumps(ringkas, ensure_ascii=False), "| seri gagal:", ", ".join(gagal) or "-")


if __name__ == "__main__":
    sys.exit(main())
