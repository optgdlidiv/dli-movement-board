/**
 * DLI TSR upload receiver (Google Apps Script web app).
 * Receives a file from /upload/, checks PIN (= station code), saves it to a
 * private Drive folder as  <root>/<date>/<shift>/<station>/<original name>,
 * and appends a row to the log sheet with status "new".
 * It does NOT read the file contents; parsing is a later step (see README).
 */
var ROOT_FOLDER_NAME = 'DLI TSR Uploads';
var LOG_SHEET_NAME   = 'DLI TSR Upload Log';
var STATIONS = ['ANVT','BRSQ','DBSI','DEC','DEE','DKZ','DLI','DSA','DSAP','DSBP',
                'DSJ','GZB','LPNR','NDLS','NZM','OKA','PTNR','SBB','SZM','TKJ'];
var SHIFTS = ['00-08','08-16','16-00'];
var MAX_BYTES = 12 * 1024 * 1024;
var ALLOWED = {'application/pdf':1,'image/jpeg':1,'image/png':1,'image/webp':1,'image/heic':1};

function json_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

function doGet() { return json_({ok: true, service: 'DLI TSR upload'}); }

function doPost(e) {
  var lock = LockService.getScriptLock();
  try {
    lock.waitLock(20000);
    var p = JSON.parse(e.postData.contents);
    var station = String(p.station || '').toUpperCase();
    var shift = String(p.shift || '');
    var date = String(p.date || '');
    var pin = String(p.pin || '').trim().toUpperCase();
    var name = String(p.name || 'file').replace(/[\\\/:*?"<>|]/g, '_').slice(0, 120);
    var mime = String(p.mime || '');

    if (STATIONS.indexOf(station) < 0) return json_({ok: false, error: 'Unknown station'});
    if (pin !== station) return json_({ok: false, error: 'Wrong PIN'});
    if (SHIFTS.indexOf(shift) < 0) return json_({ok: false, error: 'Bad shift'});
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return json_({ok: false, error: 'Bad date'});
    if (!ALLOWED[mime]) return json_({ok: false, error: 'File type not allowed (PDF, JPG, PNG only)'});

    var bytes = Utilities.base64Decode(p.data || '');
    if (!bytes.length) return json_({ok: false, error: 'Empty file'});
    if (bytes.length > MAX_BYTES) return json_({ok: false, error: 'File too large'});

    var folder = sub_(sub_(sub_(root_(), date), shift), station);
    var stamp = Utilities.formatDate(new Date(), 'Asia/Kolkata', 'HHmmss');
    var file = folder.createFile(Utilities.newBlob(bytes, mime, stamp + '_' + name));

    sheet_().appendRow([
      Utilities.formatDate(new Date(), 'Asia/Kolkata', 'yyyy-MM-dd HH:mm:ss'),
      station, date, shift, file.getName(), file.getUrl(), file.getId(), 'new'
    ]);
    return json_({ok: true, saved: file.getName()});
  } catch (err) {
    return json_({ok: false, error: 'Server error: ' + err});
  } finally {
    try { lock.releaseLock(); } catch (x) {}
  }
}

function root_() {
  var it = DriveApp.getFoldersByName(ROOT_FOLDER_NAME);
  return it.hasNext() ? it.next() : DriveApp.createFolder(ROOT_FOLDER_NAME);
}
function sub_(parent, name) {
  var it = parent.getFoldersByName(name);
  return it.hasNext() ? it.next() : parent.createFolder(name);
}
function sheet_() {
  var props = PropertiesService.getScriptProperties();
  var id = props.getProperty('LOG_SHEET_ID');
  var ss;
  if (id) { ss = SpreadsheetApp.openById(id); }
  else {
    ss = SpreadsheetApp.create(LOG_SHEET_NAME);
    ss.getSheets()[0].appendRow(['received_at','station','date','shift','file_name','file_link','file_id','status']);
    DriveApp.getFileById(ss.getId()).moveTo(root_());
    props.setProperty('LOG_SHEET_ID', ss.getId());
  }
  return ss.getSheets()[0];
}

/** Run once from the editor to authorise and create the folder + sheet. */
function setup() { root_(); sheet_(); Logger.log('Ready'); }
