// main.js - Core frontend utilities and navigation helpers
const API_BASE = '/api';

// Require login when entering the website root / landing page
(function enforceEntryLogin() {
  const path = window.location.pathname;
  if ((path === '/' || path.endsWith('/index.html')) && !localStorage.getItem('truthlens_token')) {
    window.location.replace('login.html?msg=auth_required');
  }
})();

function getToken() {
  return localStorage.getItem('truthlens_token');
}

function setToken(token) {
  localStorage.setItem('truthlens_token', token);
}

function removeToken() {
  localStorage.removeItem('truthlens_token');
  localStorage.removeItem('truthlens_user');
}

function getUser() {
  const u = localStorage.getItem('truthlens_user');
  try {
    return u ? JSON.parse(u) : null;
  } catch {
    return null;
  }
}

function setUser(user) {
  localStorage.setItem('truthlens_user', JSON.stringify(user));
}

// Authentication guard
function requireAuth() {
  if (!getToken()) {
    window.location.href = 'login.html';
  }
}

// Fetch helper with JWT header
async function apiFetch(endpoint, options = {}) {
  const headers = options.headers || {};
  const token = getToken();
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers
  });

  if (response.status === 401) {
    removeToken();
    if (!window.location.pathname.endsWith('login.html') && !window.location.pathname.endsWith('register.html')) {
      window.location.href = 'login.html';
    }
  }

  return response;
}

// Update navbar state based on login status
document.addEventListener('DOMContentLoaded', () => {
  const authActions = document.getElementById('nav-auth-actions');
  const user = getUser();
  if (authActions && user) {
    authActions.innerHTML = `
      <span style="color: var(--text-secondary); font-size: 0.9rem;">${user.name || 'User'}</span>
      <a href="dashboard.html" class="btn btn-secondary btn-sm">Dashboard</a>
      <a href="upload.html" class="btn btn-primary btn-sm">+ Verify</a>
    `;
  }

  // Intercept any verification links when not logged in
  document.querySelectorAll('a[href="upload.html"]').forEach(btn => {
    btn.addEventListener('click', (e) => {
      if (!getToken()) {
        e.preventDefault();
        window.location.href = 'login.html?redirect=upload.html&msg=auth_required';
      }
    });
  });
});
