/**
 * Outside timer for the forecasting bot (Google Apps Script, free).
 * GitHub's own schedule can be late or skip runs, and tournament questions are open for only 3 hours.
 *
 * Set up once: Project Settings > Script properties > add GH_TOKEN (a fine-grained GitHub token for
 * this one repository, permission "Actions: read and write", nothing else). Then run setup().
 * To stop: run stop(), or set the repository variable LIVE to "no".
 */
const RUNS = 'https://api.github.com/repos/Fixxu/forecast-bot/actions/workflows/forecast.yml';
const QUIET_MINUTES = 40;   // email if no run has started for this long
const BUSY_MINUTES = 110;   // a run may work for up to 90 minutes, so only worry after this

function setup() {
  stop();
  tick(true);   // fails loudly here if the token is missing or wrong
  ScriptApp.newTrigger('tick').timeBased().everyMinutes(10).create();
  console.log('Timer is on: it starts the bot every 10 minutes.');
}

function stop() {
  ScriptApp.getProjectTriggers().forEach(t => ScriptApp.deleteTrigger(t));
}

function tick(loud) {
  let problem = '';
  try {
    const runs = github('get', '/runs?branch=main&per_page=5').workflow_runs;
    // A run is already waiting or working: another would only push the waiting one aside.
    const busy = runs.some(r => r.status !== 'completed');
    if (!busy) github('post', '/dispatches', { ref: 'main' });
    const age = runs.length ? (Date.now() - new Date(runs[0].created_at)) / 60000 : 0;
    if (loud !== true && age > (busy ? BUSY_MINUTES : QUIET_MINUTES)) problem = 'No run has started for ' + Math.round(age) + ' minutes.';
  } catch (e) {
    if (loud === true) throw e;
    problem = e.message;
  }
  tell(problem);
}

function github(method, path, body) {
  const token = PropertiesService.getScriptProperties().getProperty('GH_TOKEN');
  if (!token) throw new Error('GH_TOKEN is missing from Script properties.');
  const r = UrlFetchApp.fetch(RUNS + path, {
    method: method, muteHttpExceptions: true, contentType: 'application/json',
    headers: { Authorization: 'Bearer ' + token.trim(), Accept: 'application/vnd.github+json' },
    payload: body ? JSON.stringify(body) : undefined
  });
  const code = r.getResponseCode();
  if (code >= 300) throw new Error('GitHub answered ' + code + (code === 401 ? ' (the token is wrong or has expired)' : ''));
  return r.getContentText() ? JSON.parse(r.getContentText()) : {};
}

/** One email when trouble lasts for two checks in a row, one when it clears. */
function tell(problem) {
  const p = PropertiesService.getScriptProperties();
  const count = problem ? Number(p.getProperty('BAD') || 0) + 1 : 0;
  const was = Number(p.getProperty('BAD') || 0);
  p.setProperty('BAD', String(count));
  const me = Session.getEffectiveUser().getEmail();
  if (count === 2) MailApp.sendEmail(me, 'Forecast bot timer: problem', problem + '\n\nThe bot may be missing questions.');
  if (!count && was >= 2) MailApp.sendEmail(me, 'Forecast bot timer: working again', 'Runs are starting normally.');
}
