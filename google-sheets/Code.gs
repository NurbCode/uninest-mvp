const RESPONSE_HEADERS = [
  'submitted_at', 'source', 'university', 'university_other', 'housing_stage',
  'budget_band', 'main_challenge', 'useful_feature', 'try_service', 'comment', 'consent'
];

function doPost(e) {
  try {
    const data = JSON.parse(e && e.postData && e.postData.contents || '{}');
    const properties = PropertiesService.getScriptProperties();
    const expectedToken = properties.getProperty('UNINEST_SURVEY_SHARED_SECRET') || '';
    if (!expectedToken || !constantTimeEquals(String(data.token || ''), expectedToken)) {
      return jsonResponse({ ok: false, error: 'unauthorized' });
    }
    const action = String(data.action || 'submit');
    if (action === 'read_responses') return readSurveyResponses(properties);
    if (action !== 'submit') return jsonResponse({ ok: false, error: 'unsupported_action' });
    validateSubmission(data);

    const spreadsheetId = properties.getProperty('UNINEST_SPREADSHEET_ID');
    if (!spreadsheetId) throw new Error('Missing spreadsheet configuration');
    const lock = LockService.getScriptLock();
    lock.waitLock(10000);
    try {
      const spreadsheet = SpreadsheetApp.openById(spreadsheetId);
      const sheet = spreadsheet.getSheetByName('Survey responses') || spreadsheet.insertSheet('Survey responses');
      if (sheet.getLastRow() === 0) sheet.appendRow(RESPONSE_HEADERS);
      sheet.appendRow([
        new Date(), safeCell(data.source || 'UniNest MVP'), safeCell(data.university),
        safeCell(data.university_other), safeCell(data.housing_stage), safeCell(data.budget_band),
        safeCell(data.main_challenge), safeCell(data.useful_feature), safeCell(data.try_service),
        safeCell(data.comment), Boolean(data.consent)
      ]);
      SpreadsheetApp.flush();
    } finally {
      lock.releaseLock();
    }
    return jsonResponse({ ok: true });
  } catch (error) {
    console.error(error);
    return jsonResponse({ ok: false, error: 'submission_failed' });
  }
}

function readSurveyResponses(properties) {
  const spreadsheetId = properties.getProperty('UNINEST_SPREADSHEET_ID');
  if (!spreadsheetId) throw new Error('Missing spreadsheet configuration');
  const spreadsheet = SpreadsheetApp.openById(spreadsheetId);
  const sheet = spreadsheet.getSheetByName('Survey responses');
  if (!sheet || sheet.getLastRow() < 2) return jsonResponse({ ok: true, total: 0, responses: [] });

  const values = sheet.getDataRange().getDisplayValues();
  const headerIndexes = {};
  values[0].forEach(function (header, index) { headerIndexes[String(header).trim()] = index; });
  const rows = values.slice(1).map(function (row) {
    const response = {};
    RESPONSE_HEADERS.forEach(function (header) {
      const index = headerIndexes[header];
      response[header] = index === undefined ? '' : String(row[index] || '');
    });
    return response;
  });
  return jsonResponse({ ok: true, total: rows.length, responses: rows.slice(-500).reverse() });
}

function validateSubmission(data) {
  const allowed = {
    university: ['SDU', 'KBTU', 'KazNU', 'other'],
    housing_stage: ['searching', 'recent', 'planning', 'exploring'],
    budget_band: ['under_75000', '75000_100000', '100000_150000', 'over_150000', 'not_sure'],
    main_challenge: ['price', 'distance', 'trust', 'roommates', 'availability', 'other'],
    useful_feature: ['total_cost', 'campus_route', 'verified_listings', 'roommate_search', 'chat'],
    try_service: ['yes', 'maybe', 'no']
  };
  Object.keys(allowed).forEach(function (key) {
    if (allowed[key].indexOf(data[key]) === -1) throw new Error('Invalid survey value');
  });
  if (data.consent !== true) throw new Error('Consent is required');
  if (String(data.comment || '').length > 700 || String(data.university_other || '').length > 80) {
    throw new Error('Survey field is too long');
  }
}

function safeCell(value) {
  const text = String(value == null ? '' : value).trim();
  return /^[=+@\-]/.test(text) ? "'" + text : text;
}

function constantTimeEquals(left, right) {
  if (left.length !== right.length) return false;
  let difference = 0;
  for (let i = 0; i < left.length; i++) difference |= left.charCodeAt(i) ^ right.charCodeAt(i);
  return difference === 0;
}

function jsonResponse(value) {
  return ContentService.createTextOutput(JSON.stringify(value))
    .setMimeType(ContentService.MimeType.JSON);
}
