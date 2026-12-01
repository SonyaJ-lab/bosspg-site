/**
 * bosspg.com lead forms -> Google Sheet + email + Slack.
 * Standalone script (sonya@bosspg.com) writing to the "Boss PG Website Leads" sheet.
 * Deployed as a web app: Execute as me, access Anyone.
 * Optional Slack: Project Settings > Script properties > SLACK_WEBHOOK_URL.
 */
var SHEET_ID = '1XTHRqALeyUnvkYBbDxKAQW5qZ_sCzb3NucQkqYYMbXs';
var SHEET_NAME = 'Leads';
var NOTIFY = 'info@bosspg.com';
var HEADERS = ['Received', 'Form', 'First name', 'Last name', 'Phone', 'Email', 'Property address',
  'Areas', 'Budget', 'Notes', 'SMS consent', 'Consent version', 'Page', 'Referrer'];
var KEYS = ['form', 'first_name', 'last_name', 'phone', 'email', 'address',
  'areas', 'budget', 'notes', 'sms_consent', 'consent_version', 'page', 'referrer'];
var FORM_LABELS = {
  'cash-offer': 'Cash offer request',
  'home-valuation': 'Home valuation request',
  'home-search': 'Buyer home search'
};

function clean_(v) {
  v = String(v == null ? '' : v).trim().slice(0, 2000);
  if (/^[=+\-@]/.test(v)) v = "'" + v; // never let a lead write a spreadsheet formula
  return v;
}

function sheet_() {
  var ss = SpreadsheetApp.openById(SHEET_ID);
  var sh = ss.getSheetByName(SHEET_NAME);
  if (!sh) {
    sh = ss.getSheets()[0];
    sh.setName(SHEET_NAME);
  }
  if (sh.getLastRow() === 0) {
    sh.appendRow(HEADERS);
    sh.setFrozenRows(1);
    sh.getRange(1, 1, 1, HEADERS.length).setFontWeight('bold');
  }
  return sh;
}

function doPost(e) {
  var p = (e && e.parameter) || {};
  if (p.website) return ContentService.createTextOutput('ok'); // honeypot
  if (!p.first_name && !p.phone && !p.email) return ContentService.createTextOutput('empty');

  var lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    var row = [new Date()].concat(KEYS.map(function (k) { return clean_(p[k]); }));
    sheet_().appendRow(row);
  } finally {
    lock.releaseLock();
  }

  var label = FORM_LABELS[p.form] || 'Website form';
  var name = (clean_(p.first_name) + ' ' + clean_(p.last_name)).trim();
  var lines = HEADERS.slice(1).map(function (h, i) {
    var v = clean_(p[KEYS[i]]);
    return v ? '<tr><td style="padding:4px 12px 4px 0;color:#4B515A">' + h + '</td><td style="padding:4px 0"><b>' +
      v.replace(/</g, '&lt;') + '</b></td></tr>' : '';
  }).join('');
  var sheetUrl = SpreadsheetApp.openById(SHEET_ID).getUrl();

  try {
    var mail = {
      to: NOTIFY,
      subject: 'New website lead: ' + label + (name ? ' from ' + name : ''),
      htmlBody: '<p>A new lead came in on bosspg.com.</p><table>' + lines + '</table>' +
        '<p><a href="' + sheetUrl + '">Open the Website Leads sheet</a></p>'
    };
    if (p.email && /@/.test(p.email)) mail.replyTo = clean_(p.email);
    MailApp.sendEmail(mail);
  } catch (err) { console.error('email failed', err); }

  var hook = PropertiesService.getScriptProperties().getProperty('SLACK_WEBHOOK_URL');
  if (hook) {
    try {
      var text = ':house: *New website lead* (' + label + ')\n' +
        '*' + (name || 'No name') + '*  ' + clean_(p.phone) + '  ' + clean_(p.email) + '\n' +
        (p.address ? 'Property: ' + clean_(p.address) + '\n' : '') +
        (p.areas || p.budget ? 'Looking in: ' + clean_(p.areas) + '  Budget: ' + clean_(p.budget) + '\n' : '') +
        (p.notes ? 'Notes: ' + clean_(p.notes) + '\n' : '') +
        'SMS opt-in: ' + clean_(p.sms_consent) + '\n<' + sheetUrl + '|Website Leads sheet>';
      UrlFetchApp.fetch(hook, { method: 'post', contentType: 'application/json',
        payload: JSON.stringify({ text: text }), muteHttpExceptions: true });
    } catch (err) { console.error('slack failed', err); }
  }
  return ContentService.createTextOutput('ok');
}

function doGet() {
  return ContentService.createTextOutput('Boss PG lead endpoint is running.');
}

/** Run once from the editor to approve access (Sheet, email, Slack). */
function authorize() {
  sheet_();
  Logger.log('Email quota left today: ' + MailApp.getRemainingDailyQuota());
  UrlFetchApp.fetch('https://www.google.com', { muteHttpExceptions: true });
}
