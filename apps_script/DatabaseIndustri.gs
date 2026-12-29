/**
 * Jembatan Google Sheets "Database Industri" untuk industry-data-bot (v2: satu tab per indikator).
 * Pasang: Extensions > Apps Script di Sheet Database Industri, tempel file ini,
 * jalankan siapkan() sekali (membuat TOKEN acak bila belum ada, lihat di Log), lalu
 * Deploy > New deployment > Web app (Execute as: Me, Who has access: Anyone).
 * Saat memperbarui kode: Deploy > Manage deployments > edit (ikon pensil) > Version: New version > Deploy,
 * supaya URL Web app tetap sama.
 * URL Web app -> secret INDUSTRI_SHEETS_URL, TOKEN -> secret INDUSTRI_SHEETS_TOKEN.
 * Tab Log Regulasi dan Input Manual tidak pernah ditimpa.
 */
var TETAP = {
  'Katalog': ['Indikator', 'Jenis', 'Sumber katalog', 'Frekuensi', 'Jumlah emiten', 'Status', 'Tab', 'Sumber dipakai', 'Data sejak', 'Data terakhir', 'Catatan'],
  'Catatan Gagal': ['Indikator', 'Jenis', 'Alasan', 'Dicek'],
  'Log Regulasi': ['Tanggal terbit', 'Regulasi (katalog)', 'Nomor / judul aturan', 'Ringkasan', 'Emiten terdampak', 'Link sumber', 'Dicatat oleh'],
  'Input Manual': ['Periode / tanggal', 'Indikator', 'Nilai', 'Satuan', 'Sumber', 'Dicatat oleh']
};
var GABUNGAN_LAMA = ['Komoditas Harian', 'Industri Bulanan'];

function siapkan() {
  var p = PropertiesService.getScriptProperties();
  if (!p.getProperty('TOKEN')) p.setProperty('TOKEN', Utilities.getUuid().replace(/-/g, ''));
  Logger.log(p.getProperty('TOKEN'));
  Object.keys(TETAP).forEach(function (n) { tab_(n, TETAP[n]); });
}

function tab_(nama, kolom) {
  var ss = SpreadsheetApp.getActive();
  var sh = ss.getSheetByName(nama);
  if (!sh) sh = ss.insertSheet(nama, ss.getSheets().length);
  var ada = sh.getLastColumn() ? sh.getRange(1, 1, 1, sh.getLastColumn()).getDisplayValues()[0].join('|') : '';
  if (ada !== kolom.join('|')) {
    if (sh.getLastColumn()) sh.getRange(1, 1, 1, sh.getLastColumn()).clearContent();
    sh.getRange(1, 1, 1, kolom.length).setValues([kolom]).setFontWeight('bold');
  }
  sh.setFrozenRows(1);
  var awal = ss.getSheetByName('Sheet1');
  if (awal && ss.getSheets().length > 1 && awal.getLastRow() === 0) ss.deleteSheet(awal);
  return sh;
}

function jawab_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

function doPost(e) {
  var d = JSON.parse(e.postData.contents);
  if (d.token !== PropertiesService.getScriptProperties().getProperty('TOKEN')) return jawab_({ok: false, error: 'token'});
  var kunci = LockService.getScriptLock();
  kunci.waitLock(60000);
  try {
    if (d.aksi === 'seri') return jawab_(seri_(d));
    if (d.aksi === 'ganti') return jawab_(ganti_(d.tab, d.rows));
    if (d.aksi === 'rapikan') return jawab_(rapikan_(d.urutan || []));
    return jawab_({ok: false, error: 'aksi'});
  } finally {
    kunci.releaseLock();
  }
}

/** Satu tab per indikator. Kolom pertama = tanggal/periode (kunci). ganti=true menulis ulang seluruh isi. */
function seri_(d) {
  if (!d.tab || TETAP[d.tab] || GABUNGAN_LAMA.indexOf(d.tab) >= 0) return {ok: false, error: 'tab'};
  var sh = tab_(d.tab, d.kolom), n = d.kolom.length;
  var rows = d.rows.map(function (r) { return r.slice(0, n); });
  if (d.ganti) {
    if (sh.getLastRow() > 1) sh.getRange(2, 1, sh.getLastRow() - 1, Math.max(sh.getLastColumn(), n)).clearContent();
    if (rows.length) {
      sh.getRange(2, 1, rows.length, 1).setNumberFormat('@');
      sh.getRange(2, 1, rows.length, n).setValues(rows);
    }
    return {ok: true, tab: d.tab, tulis: rows.length};
  }
  var akhir = sh.getLastRow(), mulai = Math.max(2, akhir - 399), peta = {};
  if (akhir >= 2) sh.getRange(mulai, 1, akhir - mulai + 1, 1).getDisplayValues().forEach(function (r, i) { peta[r[0]] = mulai + i; });
  var baru = [], ubah = 0;
  rows.forEach(function (r) {
    if (peta[r[0]]) { sh.getRange(peta[r[0]], 1, 1, n).setValues([r]); ubah++; }
    else baru.push(r);
  });
  if (baru.length) {
    sh.getRange(akhir + 1, 1, baru.length, 1).setNumberFormat('@');
    sh.getRange(akhir + 1, 1, baru.length, n).setValues(baru);
  }
  return {ok: true, tab: d.tab, tambah: baru.length, ubah: ubah};
}

/** Tab ringkasan yang dikelola bot (Katalog, Catatan Gagal) ditulis ulang utuh. */
function ganti_(nama, rows) {
  if (['Katalog', 'Catatan Gagal'].indexOf(nama) < 0) return {ok: false, error: 'tab'};
  var sh = tab_(nama, TETAP[nama]), n = TETAP[nama].length;
  if (sh.getLastRow() > 1) sh.getRange(2, 1, sh.getLastRow() - 1, sh.getLastColumn()).clearContent();
  if (rows.length) sh.getRange(2, 1, rows.length, n).setValues(rows.map(function (r) { return r.slice(0, n); }));
  return {ok: true, baris: rows.length};
}

/** Urutkan tab (Katalog dulu, lalu tab indikator sesuai urutan bot) dan buang tab gabungan versi lama. */
function rapikan_(urutan) {
  var ss = SpreadsheetApp.getActive(), dihapus = [];
  GABUNGAN_LAMA.forEach(function (n) { var sh = ss.getSheetByName(n); if (sh) { ss.deleteSheet(sh); dihapus.push(n); } });
  var semua = ['Katalog'].concat(urutan, ['Catatan Gagal', 'Log Regulasi', 'Input Manual']);
  semua.forEach(function (n, i) {
    var sh = ss.getSheetByName(n);
    if (sh) { ss.setActiveSheet(sh); ss.moveActiveSheet(i + 1); }
  });
  ss.setActiveSheet(ss.getSheetByName('Katalog'));
  return {ok: true, dihapus: dihapus};
}
