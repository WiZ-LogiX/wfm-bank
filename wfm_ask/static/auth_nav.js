// WFM Platform Unified Information Architecture & Navigation Controller

(() => {
  window.wfmAuth = {
    authenticated: false,
    user: null,
    role: null,
    csrfToken: '',
  };

  function getCookie(name) {
    const matches = document.cookie.match(new RegExp('(?:^|; )' + name.replace(/([\.$?*|{}\(\)\[\]\\\/\+^])/g, '\\$1') + '=([^;]*)'));
    return matches ? decodeURIComponent(matches[1]) : undefined;
  }

  // Intercept window.fetch to automatically append CSRF tokens on mutating requests
  const originalFetch = window.fetch;
  window.fetch = async function(url, options = {}) {
    const opts = { ...options };
    const method = (opts.method || 'GET').toUpperCase();
    if (!['GET', 'HEAD', 'OPTIONS', 'TRACE'].includes(method)) {
      const token = window.wfmAuth?.csrfToken || getCookie('wfm_csrf');
      if (token) {
        opts.headers = { ...(opts.headers || {}) };
        if (opts.headers instanceof Headers) {
          if (!opts.headers.has('X-CSRF-Token')) opts.headers.set('X-CSRF-Token', token);
        } else if (Array.isArray(opts.headers)) {
          if (!opts.headers.some(([k]) => k.toLowerCase() === 'x-csrf-token')) opts.headers.push(['X-CSRF-Token', token]);
        } else {
          if (!opts.headers['X-CSRF-Token'] && !opts.headers['x-csrf-token']) opts.headers['X-CSRF-Token'] = token;
        }
      }
    }
    return originalFetch(url, opts);
  };

  window.fetchWithCsrf = window.fetch;

  function renderUnifiedHeader(topbar, authData) {
    const currentPath = window.location.pathname;
    const authenticated = authData?.authenticated && authData?.user;
    const role = authData?.role || 'GUEST';

    // Clear legacy hardcoded links
    const legacyLinks = topbar.querySelectorAll('a.quiet-button, .approval-pill, .auth-nav-widget, .main-nav, .brand-link, .mobile-menu-toggle, .topbar-right');
    legacyLinks.forEach(el => el.remove());

    // 1. Brand Logo
    let brandLink = topbar.querySelector('.brand-link');
    if (!brandLink) {
      // If brand-mark exists, repurpose or replace
      const existingBrandMark = topbar.querySelector('.brand-mark');
      const existingHeading = topbar.querySelector('div:not(.topbar-right)');

      brandLink = document.createElement('a');
      brandLink.className = 'brand-link';
      brandLink.href = authenticated ? '/dashboard' : '/';
      brandLink.setAttribute('aria-label', 'WFM Knowledge Bank Home');

      const mark = document.createElement('div');
      mark.className = 'brand-mark';
      mark.setAttribute('aria-hidden', 'true');
      mark.textContent = 'W';

      const textCol = document.createElement('div');
      textCol.className = 'brand-text';
      const title = document.createElement('span');
      title.className = 'brand-title';
      title.textContent = 'WFM Platform';
      const subtitle = document.createElement('span');
      subtitle.className = 'brand-subtitle';
      subtitle.textContent = 'Internal CoE Knowledge';
      textCol.append(title, subtitle);

      brandLink.append(mark, textCol);

      if (existingBrandMark) existingBrandMark.remove();
      if (existingHeading) existingHeading.remove();
      topbar.prepend(brandLink);
    }

    // 2. Navigation bar (LEARN / WORK / ADMIN)
    const nav = document.createElement('nav');
    nav.className = 'main-nav';
    nav.setAttribute('aria-label', 'Main application navigation');

    // LEARN Group
    const learnGroup = document.createElement('div');
    learnGroup.className = 'nav-group';
    const learnLabel = document.createElement('span');
    learnLabel.className = 'nav-group-label';
    learnLabel.textContent = 'LEARN';
    learnGroup.appendChild(learnLabel);

    const learnLinks = [
      { href: '/dashboard', label: 'Dashboard' },
      { href: '/knowledge', label: 'Knowledge Bank' },
      { href: '/quiz', label: 'Quizzes' },
      { href: '/progress', label: 'Progress' },
    ];

    learnLinks.forEach(item => {
      const a = document.createElement('a');
      a.className = 'nav-link' + (currentPath === item.href ? ' active' : '');
      if (currentPath === item.href) a.setAttribute('aria-current', 'page');
      a.href = item.href;
      a.textContent = item.label;
      learnGroup.appendChild(a);
    });

    // Divider
    const divider1 = document.createElement('div');
    divider1.className = 'nav-divider';
    divider1.setAttribute('aria-hidden', 'true');

    // WORK Group
    const workGroup = document.createElement('div');
    workGroup.className = 'nav-group';
    const workLabel = document.createElement('span');
    workLabel.className = 'nav-group-label';
    workLabel.textContent = 'WORK';
    workGroup.appendChild(workLabel);

    const workLinks = [
      { href: '/', label: 'Ask WFM' },
      { href: '/calculators', label: 'Calculators' },
    ];

    workLinks.forEach(item => {
      const a = document.createElement('a');
      a.className = 'nav-link' + (currentPath === item.href ? ' active' : '');
      if (currentPath === item.href) a.setAttribute('aria-current', 'page');
      a.href = item.href;
      a.textContent = item.label;
      workGroup.appendChild(a);
    });

    nav.append(learnGroup, divider1, workGroup);

    // ADMIN Group (Practitioner & Admin)
    if (role === 'ADMIN' || role === 'PRACTITIONER') {
      const divider2 = document.createElement('div');
      divider2.className = 'nav-divider';
      divider2.setAttribute('aria-hidden', 'true');

      const adminGroup = document.createElement('div');
      adminGroup.className = 'nav-group';
      const adminLabel = document.createElement('span');
      adminLabel.className = 'nav-group-label';
      adminLabel.textContent = 'ADMIN';
      adminGroup.appendChild(adminLabel);

      if (role === 'ADMIN') {
        const curA = document.createElement('a');
        curA.className = 'nav-link' + (currentPath === '/curation' ? ' active' : '');
        if (currentPath === '/curation') curA.setAttribute('aria-current', 'page');
        curA.href = '/curation';
        curA.textContent = 'Curation';
        adminGroup.appendChild(curA);
      }

      const qA = document.createElement('a');
      qA.className = 'nav-link' + (currentPath === '/questions' ? ' active' : '');
      if (currentPath === '/questions') qA.setAttribute('aria-current', 'page');
      qA.href = '/questions';
      qA.textContent = 'Questions';
      adminGroup.appendChild(qA);

      if (role === 'ADMIN') {
        const usrA = document.createElement('a');
        usrA.className = 'nav-link' + (currentPath === '/admin' ? ' active' : '');
        if (currentPath === '/admin') usrA.setAttribute('aria-current', 'page');
        usrA.href = '/admin';
        usrA.textContent = 'Users';
        adminGroup.appendChild(usrA);
      }

      nav.append(divider2, adminGroup);
    }

    topbar.appendChild(nav);

    // 3. Topbar Right Area
    const rightArea = document.createElement('div');
    rightArea.className = 'topbar-right';

    const pill = document.createElement('div');
    pill.className = 'approval-pill';
    pill.title = 'Grounding rule: only approved internal WFM knowledge and deterministic formulas are retrieved.';
    pill.innerHTML = '<span class="status-dot"></span> Approved only';
    rightArea.appendChild(pill);

    const widget = document.createElement('div');
    widget.className = 'auth-nav-widget';

    if (authenticated) {
      const userLabel = document.createElement('span');
      userLabel.style.fontSize = '12px';
      userLabel.style.fontWeight = '600';
      userLabel.style.color = '#334155';
      userLabel.textContent = authData.user.display_name || authData.user.username;

      const badge = document.createElement('span');
      badge.style.fontSize = '10px';
      badge.style.fontWeight = '800';
      badge.style.padding = '2px 6px';
      badge.style.borderRadius = '4px';
      badge.style.textTransform = 'uppercase';
      badge.style.letterSpacing = '0.04em';

      if (role === 'ADMIN') {
        badge.style.background = '#e0e7ff';
        badge.style.color = '#4338ca';
      } else if (role === 'PRACTITIONER') {
        badge.style.background = '#e0f2fe';
        badge.style.color = '#0369a1';
      } else {
        badge.style.background = '#f1f5f9';
        badge.style.color = '#475569';
      }
      badge.textContent = role;

      const signOutBtn = document.createElement('button');
      signOutBtn.type = 'button';
      signOutBtn.className = 'quiet-button';
      signOutBtn.style.padding = '5px 9px';
      signOutBtn.style.fontSize = '11px';
      signOutBtn.textContent = 'Sign Out';
      signOutBtn.onclick = async () => {
        await window.fetchWithCsrf('/api/auth/logout', { method: 'POST' });
        window.location.href = '/login';
      };

      widget.append(userLabel, badge, signOutBtn);
    } else {
      const signInLink = document.createElement('a');
      signInLink.className = 'quiet-button';
      signInLink.style.padding = '6px 12px';
      signInLink.style.fontSize = '11px';
      signInLink.href = `/login?next=${encodeURIComponent(currentPath)}`;
      signInLink.textContent = 'Sign In';
      widget.appendChild(signInLink);
    }

    rightArea.appendChild(widget);

    // Mobile Hamburger
    const toggleBtn = document.createElement('button');
    toggleBtn.type = 'button';
    toggleBtn.className = 'mobile-menu-toggle';
    toggleBtn.setAttribute('aria-label', 'Toggle Navigation Menu');
    toggleBtn.textContent = '☰ Menu';
    toggleBtn.onclick = () => nav.classList.toggle('open');
    rightArea.appendChild(toggleBtn);

    topbar.appendChild(rightArea);
  }

  async function initAuthNav() {
    try {
      const res = await fetch('/api/auth/me');
      const data = await res.json().catch(() => ({}));

      const topbar = document.querySelector('.topbar');

      if (data.authenticated && data.user) {
        window.wfmAuth.authenticated = true;
        window.wfmAuth.user = data.user;
        window.wfmAuth.role = data.role;
        window.wfmAuth.csrfToken = data.csrf_token || getCookie('wfm_csrf') || '';
      } else {
        const currentPath = window.location.pathname;
        if (currentPath === '/curation' || currentPath === '/admin' || currentPath === '/dashboard' || currentPath === '/progress') {
          window.location.href = `/login?next=${encodeURIComponent(currentPath)}`;
          return;
        }
      }

      if (topbar) {
        renderUnifiedHeader(topbar, data);
      }
    } catch (e) {
      console.warn('Auth check error:', e);
    }
  }

  document.addEventListener('DOMContentLoaded', initAuthNav);
})();
