/**
 * Jembatan Google Sheets "Database Industri" untuk industry-data-bot.
 * Pasang: Extensions > Apps Script di Sheet Database Industri, tempel file ini,
 * jalankan siapkan() sekali (membuat TOKEN acak, lihat di Log), lalu
 * Deploy > New deployment > Web app (Execute as: Me, Who has access: Anyone).
 * URL Web app -> secret INDUSTRI_SHEETS_URL, TOKEN -> secret INDUSTRI_SHEETS_TOKEN.
 * Skrip ini tidak pernah menghapus baris data; tab Log Regulasi tidak pernah ditimpa.
 */
var KOLOM = {
  'Komoditas Harian': ['Tanggal', 'Kode', 'Indikator', 'Nilai', 'Satuan', 'Sumber', 'Diperbarui'],
  'Industri Bulanan': ['Periode', 'Kode', 'Indikator', 'Nilai', 'Satuan', 'Sumber', 'Diperbarui'],
  'Katalog': ['Indikator', 'Jenis', 'Sumber katalog', 'Frekuensi', 'Jumlah emiten', 'Status', 'Kode bot', 'Sumber dipakai', 'Data sejak', 'Data terakhir', 'Catatan'],
  'Catatan Gagal': ['Indikator', 'Jenis', 'Alasan', 'Dicek'],
  'Log Regulasi': ['Tanggal terbit', 'Regulasi (katalog)', 'Nomor / judul aturan', 'Ringkasan', 'Emiten terdampak', 'Link sumber', 'Dicatat oleh'],
  'Input Manual': ['Periode / tanggal', 'Indikator', 'Nilai', 'Satuan', 'Sumber', 'Dicatat oleh']
};

function siapkan() {
  var p = PropertiesService.getScriptProperties();
  if (!p.getProperty('TOKEN')) p.setProperty('TOKEN', Utilities.getUuid().replace(/-/g, ''));
  Logger.log('TOKEN: ' + p.getProperty('TOKEN'));
  Object.keys(KOLOM).forEach(tab_);
}

function tab_(nama) {
  var ss = SpreadsheetApp.getActive();
  var sh = ss.getSheetByName(nama);
  if (!sh) {
    sh = ss.insertSheet(nama);
    sh.getRange(1, 1, 1, KOLOM[nama].length).setValues([KOLOM[nama]]).setFontWeight('bold');
    sh.setFrozenRows(1);
  }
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
    if (d.aksi === 'upsert') return jawab_(upsert_(d.tab, d.rows));
    if (d.aksi === 'ganti') return jawab_(ganti_(d.tab, d.rows));
    if (d.aksi === 'siapkan') { Object.keys(KOLOM).forEach(tab_); return jawab_({ok: true}); }
    return jawab_({ok: false, error: 'aksi'});
  } finally {
    kunci.releaseLock();
  }
}

/** Baris berkunci (kolom 1 + kolom 2). Yang sudah ada di 1500 baris terakhir diperbarui, sisanya ditambahkan. */
function upsert_(nama, rows) {
  if (['Komoditas Harian', 'Industri Bulanan'].indexOf(nama) < 0) return {ok: false, error: 'tab'};
  var sh = tab_(nama), n = KOLOM[nama].length, akhir = sh.getLastRow();
  var mulai = Math.max(2, akhir - 1499), peta = {};
  if (akhir >= 2) {
    sh.getRange(mulai, 1, akhir - mulai + 1, 2).getDisplayValues().forEach(function (r, i) { peta[r[0] + '|' + r[1]] = mulai + i; });
  }
  var baru = [], ubah = 0;
  rows.forEach(function (r) {
    r = r.slice(0, n);
    var k = r[0] + '|' + r[1];
    if (peta[k]) { sh.getRange(peta[k], 1, 1, n).setValues([r]); ubah++; }
    else baru.push(r);
  });
  if (baru.length) {
    sh.getRange(akhir + 1, 1, baru.length, 1).setNumberFormat('@');
    sh.getRange(akhir + 1, 1, baru.length, n).setValues(baru);
  }
  return {ok: true, tambah: baru.length, ubah: ubah};
}

/** Tab ringkasan yang dikelola bot (Katalog, Catatan Gagal) ditulis ulang utuh. */
function ganti_(nama, rows) {
  if (['Katalog', 'Catatan Gagal'].indexOf(nama) < 0) return {ok: false, error: 'tab'};
  var sh = tab_(nama), n = KOLOM[nama].length;
  if (sh.getLastRow() > 1) sh.getRange(2, 1, sh.getLastRow() - 1, sh.getLastColumn()).clearContent();
  if (rows.length) sh.getRange(2, 1, rows.length, n).setValues(rows.map(function (r) { return r.slice(0, n); }));
  return {ok: true, baris: rows.length};
}
