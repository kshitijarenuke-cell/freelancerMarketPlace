/**
 * api.js — Centralized API client
 * Auto-attaches Authorization header from localStorage JWT token.
 */

const BASE_URL = "http://localhost:5001/api";

/** Get stored JWT token */
function getToken() {
  return localStorage.getItem("token");
}

/** Get current user object */
function getCurrentUser() {
  const u = localStorage.getItem("user");
  return u ? JSON.parse(u) : null;
}

/** Save auth data to localStorage */
function saveAuth(token, user) {
  localStorage.setItem("token", token);
  localStorage.setItem("user", JSON.stringify(user));
}

/** Clear auth data (logout) */
function clearAuth() {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
}

/** Check if user is logged in */
function isLoggedIn() {
  return !!getToken();
}

/**
 * Core fetch wrapper — adds auth header automatically
 * @param {string} endpoint  e.g. "/projects"
 * @param {object} options   standard fetch options
 */
async function apiFetch(endpoint, options = {}) {
  const token = getToken();

  const headers = {
    "Content-Type": "application/json",
    ...(token ? { "Authorization": `Bearer ${token}` } : {}),
    ...(options.headers || {})
  };

  const response = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers
  });

  const data = await response.json();

  if (!response.ok) {
    // Throw error with backend message
    throw new Error(data.error || `HTTP error ${response.status}`);
  }

  return data;
}

/** Convenience methods */
const api = {
  get:    (url)         => apiFetch(url, { method: "GET" }),
  post:   (url, body)   => apiFetch(url, { method: "POST",   body: JSON.stringify(body) }),
  put:    (url, body)   => apiFetch(url, { method: "PUT",    body: JSON.stringify(body) }),
  delete: (url)         => apiFetch(url, { method: "DELETE" }),
};

// Export to window for use in other scripts
window.api           = api;
window.getToken      = getToken;
window.getCurrentUser= getCurrentUser;
window.saveAuth      = saveAuth;
window.clearAuth     = clearAuth;
window.isLoggedIn    = isLoggedIn;
