// Démonstration v1.2 dans un VRAI navigateur (Chrome headless piloté par le protocole DevTools) :
// chaque étape clique sur les éléments de l'interface (aucun appel direct au serveur), comme un utilisateur.
// Usage : node demo_v12.mjs <chrome.exe> <profil> <dossier_captures> <url_base> <phase 1|2> <dossier_exemples> <dossier_telechargements>
import { spawn } from "node:child_process";
import { writeFileSync, existsSync, readdirSync, readFileSync } from "node:fs";

const [chrome, profile, outDir, base, phase, exemples, downloads] = process.argv.slice(2);
const PORT = 9334;
const proc = spawn(chrome, ["--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
  "--no-default-browser-check", `--user-data-dir=${profile}`, `--remote-debugging-port=${PORT}`, "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let target;
for (let i = 0; i < 60 && !target; i++) {
  try { target = (await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()).find((t) => t.type === "page"); }
  catch { await sleep(200); }
}
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener("open", r));
let id = 0; const waiting = new Map(); const events = []; const problems = [];
const send = (method, params = {}) => new Promise((resolve) => { const n = ++id; waiting.set(n, resolve); ws.send(JSON.stringify({ id: n, method, params })); });
ws.addEventListener("message", (m) => {
  const msg = JSON.parse(m.data);
  if (msg.id && waiting.has(msg.id)) { waiting.get(msg.id)(msg); waiting.delete(msg.id); return; }
  if (!msg.method) return;
  events.push(msg.method);
  if (msg.method === "Page.javascriptDialogOpening") {
    console.log(`   [confirmation] « ${msg.params.message} » → OK`);
    send("Page.handleJavaScriptDialog", { accept: true });
  }
  if (msg.method === "Runtime.exceptionThrown") problems.push("JS : " + msg.params.exceptionDetails.text);
  if (msg.method === "Log.entryAdded" && ["error", "warning"].includes(msg.params.entry.level)) problems.push(`${msg.params.entry.level} : ${msg.params.entry.text}`);
  if (msg.method === "Runtime.consoleAPICalled" && msg.params.type === "error") problems.push("console : " + JSON.stringify(msg.params.args.map((a) => a.value)));
});
await send("Page.enable"); await send("Runtime.enable"); await send("Log.enable"); await send("DOM.enable");
await send("Browser.setDownloadBehavior", { behavior: "allow", downloadPath: downloads });

const DESKTOP = { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false };
const PHONE = { width: 390, height: 844, deviceScaleFactor: 2, mobile: true };
let device = DESKTOP;
async function setDevice(d) {
  device = d;
  await send("Emulation.setDeviceMetricsOverride", d);
  await send("Emulation.setTouchEmulationEnabled", { enabled: d.mobile });
}
const js = async (expression) => (await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true })).result.result?.value;
async function waitLoad() {
  for (let i = 0; i < 100 && !events.includes("Page.loadEventFired"); i++) await sleep(100);
  await sleep(250);
}
async function nav(path) { events.length = 0; await send("Page.navigate", { url: base + path }); await waitLoad(); }
async function clickNav(selector) { events.length = 0; await js(`document.querySelector(${JSON.stringify(selector)}).click()`); await waitLoad(); }
async function clickAjax(selector) {
  const before = await js("document.querySelectorAll('#flashes .flash').length");
  const t0 = Date.now();
  await js(`document.querySelector(${JSON.stringify(selector)}).click()`);
  for (let i = 0; i < 100; i++) {
    const busy = await js("document.querySelectorAll('[aria-busy=true]').length");
    const n = await js("document.querySelectorAll('#flashes .flash').length");
    if (!busy && n > before) break;
    await sleep(100);
  }
  await sleep(1400); // fin de la mise en évidence des zones actualisées
  const msg = await js("document.querySelector('#flashes .flash')?.textContent.trim()");
  console.log(`   [message ${Date.now() - t0} ms] ${msg}`);
  return msg;
}
async function shot(name, { fullPage = true } = {}) {
  const height = fullPage ? await js("document.documentElement.scrollHeight") : device.height;
  const overflow = await js("document.documentElement.scrollWidth > innerWidth");
  const r = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: fullPage,
    clip: { x: 0, y: 0, width: device.width, height, scale: 1 } });
  writeFileSync(`${outDir}/${name}.png`, Buffer.from(r.result.data, "base64"));
  console.log(`   [capture] ${name}.png (${device.width}×${height}${overflow ? ", DÉBORDEMENT HORIZONTAL" : ""})`);
}
async function kpis(label) {
  const data = await js(`({ jeu: document.querySelector('.dataset-name')?.textContent.trim(),
    kpi: [...document.querySelectorAll('.grid.kpis .stat')].map(s => s.querySelector('.stat-label').textContent.trim() + ' = ' + s.querySelector('.stat-value').textContent.trim()),
    runs: [...document.querySelectorAll('.runs-list > div')].map(d => d.querySelector('dt').textContent.trim() + ' : ' + d.querySelector('dd').textContent.replace(/\\s+/g, ' ').trim()) })`);
  console.log(`   [indicateurs ${label}] jeu = ${data.jeu}\n      ${data.kpi.join("\n      ")}\n      ${data.runs.join("\n      ")}`);
  return data;
}
async function selectDataset(value) {
  events.length = 0;
  await js(`(() => { const s = document.getElementById('jeu-select'); s.value = ${JSON.stringify(value)}; s.dispatchEvent(new Event('change')); })()`);
  await waitLoad();
}
async function upload(type, file) {
  await nav("/sources");
  await js(`document.querySelector('select[name=type]').value = ${JSON.stringify(type)}`);
  const doc = await send("DOM.getDocument", { depth: 1 });
  const node = await send("DOM.querySelector", { nodeId: doc.result.root.nodeId, selector: "input[type=file]" });
  await send("DOM.setFileInputFiles", { nodeId: node.result.nodeId, files: [`${exemples}\\${file}`] });
  await js("document.querySelector('input[type=file]').dispatchEvent(new Event('change'))");
  return async () => { await clickNav("form[data-upload] button[type=submit]"); return js("location.pathname"); };
}
const step = (n, title) => console.log(`\nÉtape ${n} — ${title}`);

await setDevice(DESKTOP);
if (phase === "1") {
  step(1, "sélection du jeu de démonstration");
  await nav("/");
  await kpis("au démarrage");
  await shot("01-tableau-de-bord-initial");

  step(2, "supervision à la demande (bouton du tableau de bord)");
  await clickAjax("form[action='/supervision/lancer'] button");
  await kpis("après supervision");
  await nav("/supervision");
  await shot("02-supervision");
  await nav("/supervision?statut=DOWN");
  await shot("02b-supervision-filtre-down", { fullPage: false });

  step(3, "analyse SSH (page Analyse SSH)");
  await nav("/analyse");
  await clickAjax("form[action='/analyse/lancer'] button");
  await shot("03-analyse-ssh");
  await nav("/analyse?resultat=FAILURE&ip=203.0.113.45");
  await shot("03b-analyse-filtre-ip", { fullPage: false });

  step(4, "enregistrement des alertes");
  await nav("/analyse");
  await clickAjax("form[action='/analyse/enregistrer'] button");
  await clickAjax("form[action='/analyse/enregistrer'] button"); // second clic : aucun doublon
  await nav("/alertes");
  await shot("04-alertes");

  step(5, "création d'un incident");
  await clickNav("form[action$='/incident'] button");
  console.log(`   page : ${await js("location.pathname")}`);
  await shot("05-incident-cree", { fullPage: false });

  step(6, "changement de statut");
  await js("document.querySelector('select[name=statut]').value = 'IN_PROGRESS'; document.querySelector('input[name=commentaire]').value = 'IP 203.0.113.45 bloquée sur le pare-feu (simulé)'");
  await clickNav("form[action$='/statut'] button");
  await shot("06-incident-statut");
  await nav("/incidents");
  await shot("06b-incidents", { fullPage: false });
  await nav("/");
  const avant = await kpis("AVANT changement de jeu");
  await shot("07-avant-changement-de-jeu");

  step(7, "sélection des données inédites (sélecteur de l'en-tête)");
  await selectDataset("inedit");
  await kpis("juste après le changement");
  await shot("08-jeu-inedit-avant-traitement", { fullPage: false });

  step(8, "indicateurs du nouveau jeu (Actualiser les résultats)");
  await clickAjax("form[action='/actions/tout'] button");
  const apres = await kpis("APRÈS changement de jeu");
  console.log(`   sélecteur après actualisation ciblée : bouton « Activer » ${await js("getComputedStyle(document.querySelector('.dataset-form button')).display")}, auto-envoi ${await js("document.querySelector('.dataset-form').dataset.ready")}`);
  await shot("09-apres-changement-de-jeu");
  writeFileSync(`${outDir}/../indicateurs-avant-apres.json`, JSON.stringify({ avant, apres }, null, 2));

  step(9, "import d'un nouveau jeu fictif (Sources de données)");
  let send1 = await upload("inventory", "inventaire-annexe.csv");
  await shot("10-formulaire-import", { fullPage: false });
  const pInv = await send1();
  await shot("11-resultat-validation");
  const pSc = await (await upload("scenario", "scenario-annexe.json"))();
  const pLog = await (await upload("log", "auth-annexe.log"))();
  await (await upload("scenario", "invalide-scenario.json"))();
  await shot("12-fichier-rejete", { fullPage: false });

  step(10, "validation et activation");
  for (const p of [pInv, pSc, pLog]) {
    await nav(p);
    await clickNav("form[action$='/activer'] button");
    console.log("   " + await js("document.querySelector('#flashes .flash')?.textContent.trim()"));
  }
  await shot("13-sources-de-donnees");
  await clickNav("form[action='/jeu'] input[value=import] ~ button");
  await kpis("jeu importé, avant traitement");

  step(11, "traitement du jeu importé");
  await clickAjax("form[action='/actions/tout'] button");
  await kpis("jeu importé, après traitement");
  await shot("14-tableau-de-bord-import");

  step(12, "rapports");
  await nav("/rapports");
  await clickAjax("form[action='/rapports/generer'] button");
  await nav("/rapports");
  await shot("15-rapports");

  step(13, "téléchargement");
  await js("document.querySelector(\"a[href='/rapports/resume.txt']\").click()");
  for (let i = 0; i < 50 && !existsSync(`${downloads}/resume.txt`); i++) await sleep(100);
  console.log(`   fichiers téléchargés : ${readdirSync(downloads).join(", ")}`);
  console.log("   " + readFileSync(`${downloads}/resume.txt`, "utf8").split("\n").slice(0, 8).join("\n   "));

  step(14, "historique");
  await nav("/historique");
  await shot("16-historique");

  // Captures complémentaires
  await nav("/inventaire"); await shot("17-inventaire", { fullPage: false });
  await nav("/parametres"); await shot("18-parametres", { fullPage: false });
  await setDevice(PHONE);
  await nav("/"); await shot("19-mobile-tableau-de-bord");
  await nav("/sources"); await shot("20-mobile-sources");
  await nav("/historique"); await js("document.getElementById('menu-toggle').click()"); await sleep(400);
  await shot("21-mobile-menu", { fullPage: false });
} else {
  step(15, "persistance après redémarrage du serveur");
  await nav("/");
  await kpis("après redémarrage");
  await shot("22-apres-redemarrage");
  await nav("/historique");
  console.log(`   opérations dans l'historique : ${await js("document.querySelectorAll('tbody tr').length")}`);
  await selectDataset("demo");
  await kpis("retour au jeu de démonstration");
  await nav("/incidents/INC-0001");
  console.log(`   INC-0001 : ${await js("document.querySelector('.details dd').textContent.trim()")}, historique : ${await js("document.querySelectorAll('.timeline li').length")} ligne(s)`);
}
console.log(`\nErreurs navigateur (JS, CSP, console) : ${problems.length ? problems.join(" | ") : "aucune"}`);
ws.close(); proc.kill();
