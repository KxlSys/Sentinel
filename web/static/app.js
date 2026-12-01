// ASSR Sentinel — script de l'interface (JavaScript natif, aucune bibliothèque, fonctionne hors ligne).
// Fichier externe : la politique de sécurité du contenu interdit les scripts en ligne.
// Sans JavaScript, tout reste utilisable : chaque bouton est un formulaire POST classique.
"use strict";

document.addEventListener("DOMContentLoaded", () => {
  initMenu();
  initConfirmations();
  initAjaxForms();
  initAutoSubmit();
  initDropzones();
  initLoadingStates();
});

// ---------- Menu latéral sur petit écran ----------
function initMenu() {
  const button = document.getElementById("menu-toggle");
  const sidebar = document.getElementById("sidebar");
  if (!button || !sidebar) return;
  const close = () => { sidebar.classList.remove("is-open"); button.setAttribute("aria-expanded", "false"); };
  button.addEventListener("click", () => {
    button.setAttribute("aria-expanded", String(sidebar.classList.toggle("is-open")));
  });
  document.addEventListener("click", (event) => {
    if (sidebar.classList.contains("is-open") && !sidebar.contains(event.target) && !button.contains(event.target)) close();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && sidebar.classList.contains("is-open")) { close(); button.focus(); }
  });
}

// ---------- Confirmation avant une action importante ----------
function initConfirmations() {
  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (form.dataset.confirm && !window.confirm(form.dataset.confirm)) {
      event.preventDefault();
      event.stopImmediatePropagation();
    }
  }, true);
}

// ---------- État « en cours » des boutons (formulaires classiques) ----------
function initLoadingStates() {
  document.addEventListener("submit", (event) => {
    if (event.defaultPrevented || event.target.method.toLowerCase() !== "post") return;
    setBusy(event.target, true);
  });
  // Retour arrière du navigateur : la page peut revenir du cache avec des boutons bloqués.
  window.addEventListener("pageshow", () => document.querySelectorAll("form").forEach((f) => setBusy(f, false)));
}

function setBusy(form, busy) {
  form.querySelectorAll("button[type=submit]").forEach((button) => {
    button.disabled = busy;
    button.classList.toggle("is-loading", busy);
    button.setAttribute("aria-busy", String(busy));
  });
}

// ---------- Actions sans rechargement : POST en arrière-plan, puis actualisation ciblée ----------
function initAjaxForms() {
  document.addEventListener("submit", async (event) => {
    const form = event.target;
    if (!form.hasAttribute("data-ajax") || event.defaultPrevented) return;
    event.preventDefault();
    setBusy(form, true);
    try {
      const response = await fetch(form.action, {
        method: "POST", body: new FormData(form), credentials: "same-origin",
        headers: { "X-Requested-With": "fetch", "Accept": "application/json" },
      });
      let data;
      try { data = await response.json(); } catch (_) {
        data = { ok: false, message: `Erreur ${response.status} : réponse inattendue du serveur.`, categorie: "error" };
      }
      toast(data.message, data.categorie);
      await refreshZones();
    } catch (_) {
      toast("Serveur injoignable : vérifiez que l'application est démarrée.", "error");
    } finally {
      setBusy(form, false);
    }
  });
}

// Recharge la page courante en arrière-plan et remplace uniquement les zones [data-zone].
async function refreshZones() {
  const response = await fetch(window.location.href, { credentials: "same-origin" });
  if (!response.ok) return;
  const doc = new DOMParser().parseFromString(await response.text(), "text/html");
  document.querySelectorAll("[data-zone]").forEach((zone) => {
    const fresh = doc.querySelector(`[data-zone="${zone.dataset.zone}"]`);
    if (fresh) {
      zone.replaceWith(document.importNode(fresh, true));
    }
  });
  initAutoSubmit(); // les zones remplacées (dont le sélecteur de jeu) doivent être réinitialisées
  document.querySelectorAll("[data-zone]").forEach((zone) => {
    zone.classList.add("is-updated");
    window.setTimeout(() => zone.classList.remove("is-updated"), 1200);
  });
}

function toast(message, categorie) {
  const box = document.getElementById("flashes");
  if (!box || !message) return;
  const item = document.createElement("div");
  item.className = `flash flash-${categorie === "success" ? "success" : "error"}`;
  item.setAttribute("role", "status");
  item.textContent = message; // texte brut : aucun HTML interprété
  box.prepend(item);
  while (box.children.length > 3) box.lastElementChild.remove();
}

// ---------- Sélecteur de jeu : changement immédiat ----------
function initAutoSubmit() {
  document.querySelectorAll("form[data-auto-submit]:not([data-ready])").forEach((form) => {
    form.dataset.ready = "1";
    const select = form.querySelector("select");
    const button = form.querySelector("button");
    if (button) button.classList.add("js-hidden");
    if (select) select.addEventListener("change", () => { setBusy(form, true); form.submit(); });
  });
}

// ---------- Zone de dépôt de fichier ----------
function initDropzones() {
  document.querySelectorAll("[data-dropzone]").forEach((zone) => {
    const input = zone.querySelector("input[type=file]");
    const label = zone.querySelector("[data-dropzone-name]");
    const show = () => {
      const file = input.files[0];
      label.textContent = file ? `${file.name} — ${(file.size / 1024).toFixed(1)} Kio` : "Aucun fichier sélectionné";
      zone.classList.toggle("has-file", Boolean(file));
      zone.classList.toggle("too-big", Boolean(file && file.size > 1024 * 1024));
      if (file && file.size > 1024 * 1024) label.textContent += " : trop volumineux (1 Mio au maximum)";
    };
    input.addEventListener("change", show);
    ["dragenter", "dragover"].forEach((type) => zone.addEventListener(type, (event) => {
      event.preventDefault(); zone.classList.add("is-dragover");
    }));
    ["dragleave", "drop"].forEach((type) => zone.addEventListener(type, () => zone.classList.remove("is-dragover")));
    zone.addEventListener("drop", (event) => {
      event.preventDefault();
      if (event.dataTransfer.files.length) {
        input.files = event.dataTransfer.files;
        show();
      }
    });
  });
}
