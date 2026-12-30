# industry-data-bot

Mengisi Google Sheet **Database Industri** dengan indikator industri dan komoditas dari
Katalog indikator di Sheet pohon logika emiten VSI. Hanya sumber gratis yang dipakai.

## Tab di Sheet
| Tab | Isi | Diisi oleh |
|---|---|---|
| Satu tab per indikator (Emas, CPO, Nikel LME, Ekspor batu bara, dst.) | Tanggal/periode, nilai, sumber; riwayat sejauh sumber tersedia | Bot |
| Katalog | 86 indikator katalog, status, sumber yang dipakai, data sejak & terakhir | Bot (ditulis ulang tiap run) |
| Catatan Gagal | Indikator yang tidak bisa diambil beserta alasannya | Bot (ditulis ulang tiap run) |
| Log Regulasi | Catatan regulasi yang terbit | Manual (bot tidak pernah menimpa) |
| Input Manual | Angka yang diisi tangan | Manual |

Status di Katalog: **Aktif** (diambil bot), **Tahap 2** (sumber bisa diakses, pengambil sedang dibangun),
**Database ekonomi** (indikator makro, dicatat di econ-update--bot), **Log regulasi**, **Tidak tersedia**
(berbayar, situs menolak server GitHub, atau tidak ada data terstruktur), **Gagal** (semua sumber gagal saat run).

## Jadwal
07:17 WIB tiap hari dan 18:17 WIB hari kerja. Bisa dijalankan manual dari tab Actions (input `hanya` untuk kode tertentu).
Run pertama mengisi seluruh riwayat; run berikutnya hanya tanggal baru plus 7 hari terakhir.

## Pemasangan
1. Buka Sheet Database Industri > Extensions > Apps Script, tempel `apps_script/DatabaseIndustri.gs`.
2. Jalankan `siapkan()` sekali, salin TOKEN dari Log.
3. Deploy > New deployment > Web app, Execute as: Me, Who has access: Anyone. Salin URL-nya.
4. Di repo: Settings > Secrets and variables > Actions > New repository secret:
   `INDUSTRI_SHEETS_URL`, `INDUSTRI_SHEETS_TOKEN`, dan `BPS_API_KEY`. Jangan pakai Variables (repo publik, nilainya tampil di log).
5. Saat kode Apps Script diperbarui: Deploy > Manage deployments > ikon pensil > Version: New version > Deploy (URL tetap sama).

Seri dan sumbernya diatur di `config/seri.json`; katalog di `config/katalog.json`.

## Sumber data bulanan
- `ojk.py`: DPK, NPL, KPR, kredit UMKM, pembiayaan syariah, premi asuransi umum, dan piutang multifinance dari data.ojk.go.id.
  Lonjakan satu bulan yang langsung balik dianggap data sumber tidak lengkap: bulannya dikosongkan dan dicatat di Katalog.
- `bulanan.py`: harga properti, penjualan mobil, PMA, PDB konstruksi, dan produksi minyak (TradingView), indeks El Nino (NOAA), SCFI
  (riwayat dikumpulkan di `data/scfi.json`).
- `bps.py`, `aisi.py`, `icp.py`, `hba.py`, `regulasi.py`: BPS, AISI, Kepmen ESDM (OCR), dan JDIH kementerian.
