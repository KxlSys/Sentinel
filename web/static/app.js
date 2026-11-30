// ASSR Sentinel — seul script de l'interface : ouvrir / fermer le menu sur petit écran.
// (Fichier externe : la politique de sécurité du contenu interdit les scripts en ligne.)
document.addEventListener("DOMContentLoaded", () => {
  const button = document.getElementById("menu-toggle");
  const sidebar = document.getElementById("sidebar");
  if (!button || !sidebar) return;
  button.addEventListener("click", () => {
    const open = sidebar.classList.toggle("is-open");
    button.setAttribute("aria-expanded", String(open));
  });
  // Sur smartphone, le menu ouvert recouvre le bouton : un appui en dehors du menu le referme.
  document.addEventListener("click", (event) => {
    if (sidebar.classList.contains("is-open") && !sidebar.contains(event.target) && !button.contains(event.target)) {
      sidebar.classList.remove("is-open");
      button.setAttribute("aria-expanded", "false");
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && sidebar.classList.contains("is-open")) {
      sidebar.classList.remove("is-open");
      button.setAttribute("aria-expanded", "false");
      button.focus();
    }
  });
});
