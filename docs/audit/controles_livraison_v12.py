"""Contrôles de livraison v1.2 (hors suite de tests) : migration, isolation, obsolescence, imports,
persistance, liens / boutons, formulaires, accessibilité, performance, sauvegarde / restauration.

Usage (depuis la racine, Flask installé) : python docs/audit/controles_livraison_v12.py
Travaille dans une copie temporaire : le dépôt et out/ ne sont pas modifiés."""
import html, io, json, re, shutil, sys, tempfile, time
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # racine du dépôt (docs/audit/ → ..)
sys.path.insert(0, str(ROOT))
from web import create_app  # noqa: E402

OK, KO = [], []
def check(nom, cond, detail=""):
    (OK if cond else KO).append(nom)
    print(("OK  " if cond else "KO  ") + nom + (f" — {detail}" if detail else ""))

tmp = Path(tempfile.mkdtemp())
shutil.copy(ROOT / "config.web.json", tmp)
shutil.copytree(ROOT / "data", tmp / "data"); shutil.copytree(ROOT / "donnees_inedites", tmp / "donnees_inedites")
web = tmp / "out" / "web"

def demarrer():
    app = create_app(tmp / "config.web.json", "cle"); app.testing = True
    c = app.test_client()
    with c.session_transaction() as s: s["csrf"] = "t"
    return c
c = demarrer()
def get(u): r = c.get(u); return r.status_code, html.unescape(r.get_data(as_text=True))
def post(u, **d): return c.post(u, data={"csrf_token": "t", **d}, follow_redirects=True)
def ops(): return json.loads((web / "historique.json").read_text(encoding="utf-8"))["operations"]
def lire(p): return json.loads(p.read_text(encoding="utf-8"))

# ---------- 1. Migration v1.1 répétée ----------
web.mkdir(parents=True)
from datetime import datetime, timezone
from src import incidents as inc
from src.logs import detect_r1, detect_r2, parse_files
from src.config import load_config
cfg = load_config(tmp / "config.web.json")
ev = parse_files(list(cfg.log_paths), 2026, cfg.default_timezone).events
alertes = detect_r1(ev, cfg.r1) + detect_r2(ev, cfg.r2)
inc.save_alerts(alertes, web / "alerts.json")
items = []
inc.create_incident_from_alert(items, alertes[0], datetime(2026, 11, 30, 12, tzinfo=timezone.utc))
inc.save_incidents(items, web / "incidents.json")
originaux = {n: (web / n).read_bytes() for n in ("alerts.json", "incidents.json")}
for _ in range(3):
    get("/"); c = demarrer(); get("/alertes")
migrations = [o for o in ops() if o["action"] == "Reprise des données v1.1"]
check("migration v1.1 exécutée une seule fois (3 redémarrages, 6 requêtes)", len(migrations) == 1, f"{len(migrations)} entrée(s)")
demo = web / "jeux" / "demo"
check("alertes v1.1 conservées sans doublon", len(lire(demo / "alerts.json")["alerts"]) == len(alertes) == 4)
check("incident v1.1 conservé", [i["incident_id"] for i in lire(demo / "incidents.json")["incidents"]] == ["INC-0001"])
check("fichiers v1.1 d'origine intacts", all((web / n).read_bytes() == b for n, b in originaux.items()))
_, page = get("/alertes"); check("alertes v1.1 visibles dans l'interface", "Alertes enregistrées (4)" in page)
r = post("/actions/analyser"); m = re.search(r"(\d+) nouvelle\(s\) enregistrée\(s\), (\d+) au total", html.unescape(r.get_data(as_text=True)))
check("nouvelle analyse sur données migrées : 0 doublon", m and m.groups() == ("0", "4"), m.group(0) if m else "?")
_, page = get("/alertes")
check("alerte migrée toujours liée à INC-0001", "INC-0001" in page and 'href="/incidents/INC-0001"' in c.get("/alertes").get_data(as_text=True))

# ---------- 2. Isolation ----------
post("/jeu", jeu="inedit"); post("/actions/tout")
check("isolation : jeu inédit sans incident de la démo", not (web / "jeux/inedit/incidents.json").exists())
ids_demo = {a["alert_id"] for a in lire(demo / "alerts.json")["alerts"]}
ids_ined = {a["alert_id"] for a in lire(web / "jeux/inedit/alerts.json")["alerts"]}
check("isolation : alertes disjointes démo / inédit", ids_demo.isdisjoint(ids_ined), f"{len(ids_demo)} / {len(ids_ined)}")

# ---------- 3. Imports et obsolescence après remplacement ----------
EX = ROOT / "exemples_import"
def importer(t, nom, contenu=None):
    r = c.post("/sources/importer", content_type="multipart/form-data",
               data={"csrf_token": "t", "type": t, "fichier": (io.BytesIO(contenu if contenu is not None else (EX / nom).read_bytes()), nom)})
    return r.headers["Location"].rsplit("/", 1)[1]
ids = {t: importer(t, n) for t, n in (("inventory", "inventaire-annexe.csv"), ("scenario", "scenario-annexe.json"), ("log", "auth-annexe.log"))}
for i in ids.values(): post(f"/sources/{i}/activer")
post("/jeu", jeu="import"); post("/actions/tout")
cle1 = next(p.name for p in (web / "jeux").iterdir() if p.name.startswith("import-"))
log2 = (EX / "auth-annexe.log").read_text(encoding="utf-8").replace("203.0.113.77", "203.0.113.88").encode()
nouveau = importer("log", "auth-annexe-v2.log", log2); post(f"/sources/{nouveau}/activer")
_, page = get("/")
check("remplacement → résultats précédents non présentés comme actuels", "analyse non lancée" in page)
post("/actions/tout"); _, page = get("/analyse")
cles = sorted(p.name for p in (web / "jeux").iterdir() if p.name.startswith("import-"))
check("remplacement d'un fichier source → nouveau dossier de résultats, anciens conservés", len(cles) == 2 and cle1 in cles, str(cles))
check("nouvelle analyse sur le fichier remplacé", "203.0.113.88" in page and "203.0.113.77" not in page)
post(f"/sources/{ids['log']}/activer"); _, page = get("/")
check("retour au fichier d'origine → résultats d'origine retrouvés", "analyse non lancée" not in page and ">3<" in c.get("/").get_data(as_text=True))
# obsolescence d'un jeu fourni après modification du fichier source
post("/jeu", jeu="demo"); post("/supervision/lancer"); post("/analyse/lancer")
log = tmp / "data" / "ssh.log"; sauvegarde_log = log.read_bytes()
log.write_bytes(sauvegarde_log + b"Nov 30 23:59:00 srv-web-01 sshd[9999]: Failed password for root from 203.0.113.250 port 1 ssh2\n")
_, page = get("/analyse")
check("analyse obsolète après modification du journal source", ">obsolète<" in page)
r = c.post("/analyse/enregistrer", data={"csrf_token": "t"}, headers={"X-Requested-With": "fetch"})
check("enregistrement refusé tant que l'analyse est obsolète", r.status_code == 400 and "obsolète" in r.get_json()["message"])
log.write_bytes(sauvegarde_log)

# ---------- 4. Sécurité des imports ----------
cas = [("log", "a.log", b"x" * (1024 * 1024 + 1), 302), ("log", "a.log", b"x" * (3 * 1024 * 1024), 302),
       ("scenario", "a.php", b"<?php ?>", 302), ("log", "a.log", b"\xff\xfe\x00", 302)]
avant = len(list((web / "imports/fichiers").iterdir()))
for t, n, contenu, code in cas:
    r = c.post("/sources/importer", content_type="multipart/form-data", data={"csrf_token": "t", "type": t, "fichier": (io.BytesIO(contenu), n)})
    check(f"import refusé : {n} {len(contenu)} o", r.status_code == code and r.headers["Location"].endswith("/sources"))
check("aucun fichier refusé conservé", len(list((web / "imports/fichiers").iterdir())) == avant)
r = c.post("/sources/importer", content_type="multipart/form-data", data={"type": "log", "fichier": (io.BytesIO(b"x"), "a.log")})
check("import sans jeton CSRF → 400", r.status_code == 400)
check("route ordinaire > 16 Kio → 413", c.post("/jeu", data={"csrf_token": "t", "x": "y" * 20000}).status_code == 413)

# ---------- 5. Persistance ----------
post("/jeu", jeu="inedit"); avant = c.get("/").get_data(as_text=True)
c = demarrer(); apres = c.get("/").get_data(as_text=True)
norm = lambda h: re.sub(r'name="csrf_token" value="[^"]*"', "", h)
check("persistance après redémarrage : tableau de bord identique", norm(avant) == norm(apres))

# ---------- 6. Liens, boutons, formulaires, accessibilité, performance ----------
class P(HTMLParser):
    def __init__(s): super().__init__(); s.liens, s.forms, s.ids, s.labels, s.champs, s.boutons, s.dans_label = set(), [], set(), set(), [], [], 0
    def handle_starttag(s, tag, a):
        a = dict(a)
        if "id" in a: s.ids.add(a["id"])
        if tag == "a" and a.get("href", "").startswith("/"): s.liens.add(a["href"])
        if tag == "form": s.forms.append(a)
        if tag == "label":
            s.dans_label += 1
            if a.get("for"): s.labels.add(a["for"])
        if tag in ("input", "select") and a.get("type") not in ("hidden", "submit"): s.champs.append(dict(a, _dans_label=s.dans_label > 0))
        if tag == "button": s.boutons.append(a)
    def handle_endtag(s, tag):
        if tag == "label": s.dans_label -= 1
vus, a_voir, temps, problemes = set(), ["/"], [], []
while a_voir:
    u = a_voir.pop()
    if u in vus or u.startswith("/rapports/") or u.startswith("/static/"): continue
    vus.add(u); t0 = time.perf_counter(); r = c.get(u); temps.append((time.perf_counter() - t0, u))
    if r.status_code != 200: problemes.append(f"{u} → {r.status_code}"); continue
    p = P(); p.feed(r.get_data(as_text=True))
    a_voir += [l for l in p.liens if l not in vus]
    for f in p.forms:
        if f.get("method", "get").lower() == "post" and 'name="csrf_token"' not in r.get_data(as_text=True): problemes.append(f"{u} : formulaire sans CSRF")
    for ch in p.champs:
        if ch.get("id") not in p.labels and not ch.get("aria-label") and not ch["_dans_label"]: problemes.append(f"{u} : champ {ch.get('name')} sans libellé associé")
    for b in p.boutons:
        if b.get("type") not in ("submit", "button"): problemes.append(f"{u} : bouton sans type")
    for f in p.forms:  # chaque action POST doit exister (pas de 404/405)
        if f.get("method", "").lower() == "post":
            code = c.post(f["action"], data={}).status_code  # sans jeton : 400 attendu (CSRF) et non 404/405
            if code != 400: problemes.append(f"{u} : action {f['action']} → {code}")
for nom in ("supervision.csv", "alertes-incidents.json", "resume.txt"):
    post("/rapports/generer"); code = c.get(f"/rapports/{nom}").status_code
    if code != 200: problemes.append(f"/rapports/{nom} → {code}")
check(f"{len(vus)} pages parcourues : liens, boutons, actions POST, libellés de formulaire", not problemes, "; ".join(problemes[:8]))
temps.sort(reverse=True)
check("performance : chaque page < 300 ms (client de test)", temps[0][0] < 0.3, f"max {temps[0][0]*1000:.0f} ms ({temps[0][1]}), médiane {sorted(t for t,_ in temps)[len(temps)//2]*1000:.0f} ms")
t0 = time.perf_counter(); post("/actions/tout"); check("performance : actualisation complète < 1 s", time.perf_counter() - t0 < 1, f"{(time.perf_counter()-t0)*1000:.0f} ms")
# Validation des formulaires
for d, attendu in (({"jeu": "x"}, 400),):
    check("formulaire jeu inconnu → 400", c.post("/jeu", data={"csrf_token": "t", **d}).status_code == attendu)
post("/jeu", jeu="demo"); r = post("/incidents/INC-0001/statut", statut="RESOLVED"); check("transition interdite refusée (formulaire)", "interdite" in html.unescape(r.get_data(as_text=True)))
check("erreurs HTTP : 404 page Sentinel", "Page introuvable" in html.unescape(c.get("/inexistant").get_data(as_text=True)))
check("erreurs HTTP : 405 page Sentinel", c.get("/actions/tout").status_code == 405)

# ---------- 7. Sauvegarde / restauration ----------
sauvegarde = Path(tempfile.mkdtemp()) / "web"; shutil.copytree(web, sauvegarde)
ref = c.get("/historique").get_data(as_text=True)
shutil.rmtree(web); c = demarrer()
check("après suppression de out/web : démarrage propre (jeu de démo, vide)", "supervision non lancée" in c.get("/").get_data(as_text=True))
shutil.rmtree(web, ignore_errors=True); shutil.copytree(sauvegarde, web); c = demarrer()
check("restauration de out/web : historique identique", norm(c.get("/historique").get_data(as_text=True)) == norm(ref))

print(f"\n{len(OK)} contrôle(s) réussi(s), {len(KO)} échec(s)")
