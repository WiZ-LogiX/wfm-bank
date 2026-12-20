let csrfToken = '';

    async function checkAuth() {
      try {
        const res = await fetch('/api/auth/me');
        const data = await res.json();
        if (!data.authenticated || data.role !== 'ADMIN') {
          alert('Access denied. Administrator privileges required.');
          window.location.href = '/login?next=/admin';
          return false;
        }
        csrfToken = data.csrf_token;
        return true;
      } catch (err) {
        window.location.href = '/login?next=/admin';
        return false;
      }
    }

    async function loadUsers() {
      const tbody = document.getElementById('user-list');
      try {
        const res = await fetch('/api/admin/users');
        if (!res.ok) throw new Error('Failed to fetch users');
        const data = await res.json();
        tbody.innerHTML = '';
        if (!data.items || data.items.length === 0) {
          tbody.innerHTML = '<tr><td colspan="6" class="muted">No users found.</td></tr>';
          return;
        }
        data.items.forEach(u => {
          const tr = document.createElement('tr');
          const roleClass = 'badge badge-' + u.role.toLowerCase();
          const statusClass = 'badge badge-' + u.status.toLowerCase();
          const nextStatus = u.status === 'ACTIVE' ? 'DISABLED' : 'ACTIVE';
          const nextStatusLabel = u.status === 'ACTIVE' ? 'Disable' : 'Enable';
          const nextStatusClass = u.status === 'ACTIVE' ? 'action-btn danger' : 'action-btn';

          tr.innerHTML = `
            <td><strong>\${u.username}</strong></td>
            <td>\${u.display_name}</td>
            <td><span class="\${roleClass}">\${u.role}</span></td>
            <td><span class="\${statusClass}">\${u.status}</span></td>
            <td>\${u.last_login_at ? u.last_login_at.substring(0, 16).replace('T', ' ') : 'Never'}</td>
            <td>
              <button class="action-btn" onclick="changeRole('\${u.id}', '\${u.role}')">Role</button>
              <button class="\${nextStatusClass}" onclick="toggleStatus('\${u.id}', '\${nextStatus}')">\${nextStatusLabel}</button>
            </td>
          `;
          tbody.appendChild(tr);
        });
      } catch (err) {
        tbody.innerHTML = `<tr><td colspan="6" class="muted">Error: \${err.message}</td></tr>`;
      }
    }

    async function toggleStatus(userId, targetStatus) {
      if (!confirm(`Are you sure you want to set status to \${targetStatus}?`)) return;
      try {
        const res = await fetch(`/api/admin/users/\${userId}/status`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRF-Token': csrfToken
          },
          body: JSON.stringify({ status: targetStatus })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.message || body.error || 'Failed to update user status');
        loadUsers();
      } catch (err) {
        alert('Error: ' + err.message);
      }
    }

    async function changeRole(userId, currentRole) {
      const newRole = prompt('Enter new role (LEARNER, PRACTITIONER, ADMIN):', currentRole);
      if (!newRole || newRole === currentRole) return;
      const upperRole = newRole.trim().toUpperCase();
      if (!['LEARNER', 'PRACTITIONER', 'ADMIN'].includes(upperRole)) {
        alert('Invalid role. Must be LEARNER, PRACTITIONER, or ADMIN.');
        return;
      }
      try {
        const res = await fetch(`/api/admin/users/\${userId}/role`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRF-Token': csrfToken
          },
          body: JSON.stringify({ role: upperRole })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.message || body.error || 'Failed to update user role');
        loadUsers();
      } catch (err) {
        alert('Error: ' + err.message);
      }
    }

    document.getElementById('create-user-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const statusDiv = document.getElementById('create-status');
      statusDiv.className = 'status-msg';
      statusDiv.style.display = 'none';

      const username = document.getElementById('new-username').value.trim();
      const displayName = document.getElementById('new-displayname').value.trim();
      const password = document.getElementById('new-password').value;
      const role = document.getElementById('new-role').value;

      try {
        const res = await fetch('/api/admin/users', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRF-Token': csrfToken
          },
          body: JSON.stringify({ username, display_name: displayName, password, role })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.message || body.error || 'Failed to create user');

        statusDiv.className = 'status-msg success';
        statusDiv.textContent = `User \${body.username} created successfully!`;
        statusDiv.style.display = 'block';
        document.getElementById('create-user-form').reset();
        loadUsers();
      } catch (err) {
        statusDiv.className = 'status-msg error';
        statusDiv.textContent = 'Error: ' + err.message;
        statusDiv.style.display = 'block';
      }
    });

    document.getElementById('logout-btn').addEventListener('click', async () => {
      await fetch('/api/auth/logout', { method: 'POST', headers: { 'X-CSRF-Token': csrfToken } });
      window.location.href = '/login';
    });

    document.addEventListener('DOMContentLoaded', async () => {
      const ok = await checkAuth();
      if (ok) loadUsers();
    });
