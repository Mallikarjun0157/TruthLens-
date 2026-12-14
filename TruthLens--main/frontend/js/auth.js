// auth.js - Authentication handler
document.addEventListener('DOMContentLoaded', () => {
  const loginForm = document.getElementById('login-form');
  const registerForm = document.getElementById('register-form');
  const errorBox = document.getElementById('error-message');
  const successBox = document.getElementById('success-message');

  const urlParams = new URLSearchParams(window.location.search);
  const redirectTarget = urlParams.get('redirect') || 'dashboard.html';

  if (urlParams.get('msg') === 'auth_required' && errorBox) {
    errorBox.textContent = 'Account required: Please register or sign in to verify content.';
    errorBox.style.display = 'block';
  }

  // Preserve redirect query parameter on switch links
  document.querySelectorAll('a[href*="login.html"], a[href*="register.html"]').forEach(link => {
    if (urlParams.get('redirect')) {
      const base = link.getAttribute('href').split('?')[0];
      link.setAttribute('href', `${base}?redirect=${encodeURIComponent(urlParams.get('redirect'))}`);
    }
  });

  function showError(msg) {
    if (errorBox) {
      errorBox.textContent = msg;
      errorBox.style.display = 'block';
    }
  }

  function showSuccess(msg) {
    if (successBox) {
      successBox.textContent = msg;
      successBox.style.display = 'block';
    }
  }

  // Handle Email Login
  if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (errorBox) errorBox.style.display = 'none';

      const email = document.getElementById('email').value.trim();
      const password = document.getElementById('password').value;

      try {
        const res = await fetch('/api/auth/login', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, password })
        });
        const data = await res.json();

        if (res.ok && data.access_token) {
          localStorage.setItem('truthlens_token', data.access_token);
          localStorage.setItem('truthlens_user', JSON.stringify(data.user));
          window.location.href = redirectTarget;
        } else {
          showError(data.error || 'Invalid email or password.');
        }
      } catch (err) {
        showError('Unable to connect to server. Please check backend status.');
      }
    });
  }

  // Handle Email Register
  if (registerForm) {
    registerForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (errorBox) errorBox.style.display = 'none';
      if (successBox) successBox.style.display = 'none';

      const name = document.getElementById('name').value.trim();
      const email = document.getElementById('email').value.trim();
      const password = document.getElementById('password').value;
      const confirm = document.getElementById('confirm_password').value;

      if (password !== confirm) {
        showError('Passwords do not match.');
        return;
      }

      if (password.length < 8) {
        showError('Password must be at least 8 characters long.');
        return;
      }

      try {
        const res = await fetch('/api/auth/register', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name, email, password })
        });
        const data = await res.json();

        if (res.ok) {
          showSuccess('Registration successful! Redirecting to sign in...');
          setTimeout(() => {
            const redirectParam = urlParams.get('redirect') ? `?redirect=${encodeURIComponent(urlParams.get('redirect'))}` : '';
            window.location.href = `login.html${redirectParam}`;
          }, 1500);
        } else {
          showError(data.error || 'Registration failed. Email may already be in use.');
        }
      } catch (err) {
        showError('Unable to connect to server.');
      }
    });
  }
});
