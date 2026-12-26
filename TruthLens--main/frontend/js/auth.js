// auth.js - Authentication handler
document.addEventListener('DOMContentLoaded', () => {
  // Attach Show/Hide toggle to all password inputs (login, register, forgot-password)
  document.querySelectorAll('input[type="password"]').forEach(input => {
    const wrapper = document.createElement('div');
    wrapper.style.position = 'relative';
    wrapper.style.display = 'flex';
    wrapper.style.alignItems = 'center';
    if (input.style.marginTop) {
      wrapper.style.marginTop = input.style.marginTop;
      input.style.marginTop = '0';
    }
    input.parentNode.insertBefore(wrapper, input);
    wrapper.appendChild(input);

    input.style.paddingRight = '64px';

    const toggleBtn = document.createElement('button');
    toggleBtn.type = 'button';
    toggleBtn.textContent = 'Show';
    toggleBtn.setAttribute('aria-label', 'Show password');
    toggleBtn.style.cssText = [
      'position: absolute',
      'right: 10px',
      'background: transparent',
      'border: none',
      'color: var(--accent-primary, #38BDF8)',
      'font-size: 0.8rem',
      'font-weight: 600',
      'cursor: pointer',
      'padding: 4px 6px'
    ].join(';');

    toggleBtn.addEventListener('click', () => {
      const isHidden = input.type === 'password';
      input.type = isHidden ? 'text' : 'password';
      toggleBtn.textContent = isHidden ? 'Hide' : 'Show';
      toggleBtn.setAttribute('aria-label', isHidden ? 'Hide password' : 'Show password');
    });

    wrapper.appendChild(toggleBtn);
  });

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

      if (!/^[A-Za-z]+(?:\s+[A-Za-z]+)*$/.test(name)) {
        showError('Full name must contain only letters and spaces (no digits or special characters).');
        return;
      }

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

  // Handle Forgot Password (Step 1: Request token)
  const forgotForm = document.getElementById('forgot-password-form');
  const resetForm = document.getElementById('reset-password-form');
  if (forgotForm && resetForm) {
    let resetEmailValue = '';
    forgotForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (errorBox) errorBox.style.display = 'none';
      if (successBox) successBox.style.display = 'none';

      resetEmailValue = document.getElementById('reset-email').value.trim();
      try {
        const res = await fetch('/api/auth/forgot-password', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: resetEmailValue })
        });
        const data = await res.json();
        if (res.ok) {
          let msg = data.message || 'Reset instructions generated.';
          if (data.reset_token) {
            document.getElementById('reset-token').value = data.reset_token;
            msg += ' (Dev token auto-filled below.)';
          }
          showSuccess(msg);
          forgotForm.style.display = 'none';
          resetForm.style.display = 'block';
        } else {
          showError(data.error || 'Could not process password reset request.');
        }
      } catch (err) {
        showError('Unable to connect to server.');
      }
    });

    // Step 2: Submit reset token + new password
    resetForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (errorBox) errorBox.style.display = 'none';
      if (successBox) successBox.style.display = 'none';

      const token = document.getElementById('reset-token').value.trim();
      const newPassword = document.getElementById('new-password').value;
      const confirmPassword = document.getElementById('confirm-new-password').value;

      if (newPassword !== confirmPassword) {
        showError('Passwords do not match.');
        return;
      }
      if (newPassword.length < 8) {
        showError('Password must be at least 8 characters long.');
        return;
      }

      try {
        const res = await fetch('/api/auth/reset-password', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: resetEmailValue, token, new_password: newPassword })
        });
        const data = await res.json();
        if (res.ok) {
          showSuccess('Password reset successful! Redirecting to sign in...');
          setTimeout(() => {
            window.location.href = 'login.html';
          }, 1500);
        } else {
          showError(data.error || 'Invalid or expired reset token.');
        }
      } catch (err) {
        showError('Unable to connect to server.');
      }
    });
  }
});
