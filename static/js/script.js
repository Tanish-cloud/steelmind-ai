/**
 * SteelMind AI — script.js
 * Global UI interactions: sidebar toggle, tooltips, shared utilities.
 */

"use strict";

/* ── Sidebar toggle ─────────────────────────────────────────────────────────── */
(function initSidebar() {
  const sidebar  = document.getElementById("sidebar");
  const toggle   = document.getElementById("sidebarToggle");
  const main     = document.getElementById("main-content");
  if (!sidebar || !toggle) return;

  toggle.addEventListener("click", () => {
    const isMobile = window.innerWidth <= 768;
    if (isMobile) {
      sidebar.classList.toggle("open");
    } else {
      const collapsed = sidebar.dataset.collapsed === "true";
      sidebar.dataset.collapsed = !collapsed;
      if (!collapsed) {
        sidebar.style.width = "60px";
        main.style.marginLeft = "60px";
        document.querySelectorAll(".sidebar-link span, .brand-text, .sidebar-footer .status-text")
          .forEach(el => el.style.display = "none");
      } else {
        sidebar.style.width = "";
        main.style.marginLeft = "";
        document.querySelectorAll(".sidebar-link span, .brand-text, .sidebar-footer .status-text")
          .forEach(el => el.style.display = "");
      }
    }
  });

  // Close sidebar on mobile overlay click
  document.addEventListener("click", (e) => {
    if (
      window.innerWidth <= 768 &&
      sidebar.classList.contains("open") &&
      !sidebar.contains(e.target) &&
      !toggle.contains(e.target)
    ) {
      sidebar.classList.remove("open");
    }
  });
})();

/* ── Bootstrap tooltips ─────────────────────────────────────────────────────── */
(function initTooltips() {
  if (typeof bootstrap === "undefined") return;
  document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(el => {
    new bootstrap.Tooltip(el);
  });
})();

/* ── Auto-dismiss alerts ────────────────────────────────────────────────────── */
(function initAlertDismiss() {
  document.querySelectorAll(".alert-dismissible.fade.show").forEach(alert => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      bsAlert?.close();
    }, 6000);
  });
})();

/* ── Shared utility: format file size ──────────────────────────────────────── */
window.SteelMind = window.SteelMind || {};

window.SteelMind.formatBytes = function (bytes, decimals = 1) {
  if (!bytes) return "0 B";
  const k = 1024;
  const dm = decimals < 0 ? 0 : decimals;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + " " + sizes[i];
};

/* ── Shared utility: escape HTML ────────────────────────────────────────────── */
window.SteelMind.esc = function (str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
};

/* ── Active nav highlight (fallback) ───────────────────────────────────────── */
(function highlightActiveNav() {
  const path = window.location.pathname;
  document.querySelectorAll(".sidebar-link").forEach(link => {
    if (link.getAttribute("href") === path) {
      link.classList.add("active");
    }
  });
})();