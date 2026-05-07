/**
 * utils.js — Shared UI utilities used across all pages
 */

/** Show a toast notification */
function showToast(message, type = "success") {
  let toast = document.getElementById("toast");
  if (!toast) {
    toast = document.createElement("div");
    toast.id = "toast";
    toast.className = "toast";
    document.body.appendChild(toast);
  }
  toast.textContent = message;
  toast.className = `toast toast-${type} show`;
  setTimeout(() => toast.classList.remove("show"), 3500);
}

/** Format a date string to readable format */
function formatDate(isoString) {
  if (!isoString) return "N/A";
  return new Date(isoString).toLocaleDateString("en-US", {
    year: "numeric", month: "short", day: "numeric"
  });
}

/** Format currency in INR */
function formatMoney(amount) {
  return "₹" + Number(amount).toLocaleString("en-IN", { minimumFractionDigits: 0 });
}

/** Render star rating */
function renderStars(rating) {
  const full  = Math.floor(rating);
  const half  = rating - full >= 0.5 ? 1 : 0;
  const empty = 5 - full - half;
  return "★".repeat(full) + (half ? "½" : "") + "☆".repeat(empty);
}

/** Get status badge HTML */
function statusBadge(status) {
  return `<span class="badge badge-${status.replace(" ", "-")}">${status}</span>`;
}

/** Get category badge HTML */
function categoryBadge(cat) {
  return `<span class="badge badge-category">${cat}</span>`;
}

/** Redirect if not logged in */
function requireAuth() {
  if (!isLoggedIn()) {
    window.location.href = "../pages/login.html";
    return false;
  }
  return true;
}

/** Redirect if wrong role */
function requireRole(role) {
  const user = getCurrentUser();
  if (!user || user.role !== role) {
    showToast("Access denied for your role.", "error");
    return false;
  }
  return true;
}

/** Render the sidebar user badge */
function renderSidebarUser() {
  const user = getCurrentUser();
  if (!user) return;
  const nameEl = document.getElementById("sidebar-user-name");
  const roleEl = document.getElementById("sidebar-user-role");
  const avatarEl = document.getElementById("sidebar-avatar");
  if (nameEl) nameEl.textContent = user.name;
  if (roleEl) roleEl.textContent = user.role;
  if (avatarEl) avatarEl.textContent = user.name.charAt(0).toUpperCase();
}

/** Mark active nav link */
function markActiveNav(pageId) {
  document.querySelectorAll(".nav-link").forEach(link => {
    link.classList.toggle("active", link.dataset.page === pageId);
  });
}

/** Show/hide role-specific nav items */
function setupRoleNav() {
  const user = getCurrentUser();
  if (!user) return;
  document.querySelectorAll("[data-role]").forEach(el => {
    el.style.display = el.dataset.role === user.role ? "" : "none";
  });
}

/** Logout handler */
function logout() {
  clearAuth();
  window.location.href = "../pages/login.html";
}

window.showToast      = showToast;
window.formatDate     = formatDate;
window.formatMoney    = formatMoney;
window.renderStars    = renderStars;
window.statusBadge    = statusBadge;
window.categoryBadge  = categoryBadge;
window.requireAuth    = requireAuth;
window.requireRole    = requireRole;
window.renderSidebarUser = renderSidebarUser;
window.markActiveNav  = markActiveNav;
window.setupRoleNav   = setupRoleNav;
window.logout         = logout;
