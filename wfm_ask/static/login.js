document.addEventListener('DOMContentLoaded', () => {
      const form = document.getElementById('login-form');
      const feedback = document.getElementById('feedback');
      const submitBtn = document.getElementById('submit-btn');

      // If already logged in, redirect to home
      fetch('/api/auth/me')
        .then(res => res.json())
        .then(data => {
          if (data.authenticated) {
            window.location.href = '/';
          }
        })
        .catch(() => {});

      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        feedback.className = 'login-feedback';
        feedback.style.display = 'none';
        submitBtn.disabled = true;
        submitBtn.textContent = 'Signing in…';

        const username = document.getElementById('username').value.trim();
        const password = document.getElementById('password').value;

        try {
          const res = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
          });

          const body = await res.json().catch(() => ({}));

          if (!res.ok) {
            feedback.textContent = body.message || body.error || 'Authentication failed.';
            feedback.className = 'login-feedback error';
            feedback.style.display = 'block';
            submitBtn.disabled = false;
            submitBtn.textContent = 'Sign In';
            return;
          }

          feedback.textContent = 'Signed in successfully. Redirecting…';
          feedback.className = 'login-feedback success';
          feedback.style.display = 'block';

          setTimeout(() => {
            const redirectUrl = new URLSearchParams(window.location.search).get('next') || '/';
            window.location.href = redirectUrl;
          }, 400);

        } catch (err) {
          feedback.textContent = 'Network or server error during login: ' + err.message;
          feedback.className = 'login-feedback error';
          feedback.style.display = 'block';
          submitBtn.disabled = false;
          submitBtn.textContent = 'Sign In';
        }
      });
    });
