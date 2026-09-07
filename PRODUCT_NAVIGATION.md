# WFM Platform Information Architecture & Navigation Specification

**Date:** September 6, 2026  
**Document:** `PRODUCT_NAVIGATION.md`  
**Purpose:** Establish a unified, role-aware Information Architecture (IA) and navigation contract connecting all platform capabilities into a coherent experience.

---

## 1. Information Architecture Overview

The WFM Knowledge Bank platform organizes all features into three distinct operational domains:

```
                                  WFM PLATFORM
                                       │
        ┌──────────────────────────────┼──────────────────────────────┐
        │                              │                              │
     ▼ LEARN                        ▼ WORK                         ▼ ADMIN
  Self-Paced Mastery             Operational CoE              Governance & Controls
  ──────────────────             ───────────────              ─────────────────────
  • Dashboard (`/dashboard`)     • Ask WFM (`/`)              • Knowledge Curation (`/curation`)
  • Knowledge Bank (`/knowledge`)• Calculators (`/calculators`)• Question Bank (`/questions`)
  • Quizzes (`/quiz`)                                         • User Administration (`/admin`)
  • Progress (`/progress`)
```

---

## 2. Role-Based Navigation Matrix

Every page loads a unified navigation header driven by `auth_nav.js`. Navigation items dynamically adapt to the user's role:

| Navigation Item | URL Route | Domain | Learner | Practitioner | Administrator | Anonymous / Guest |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| **Brand Logo** | `/dashboard` (or `/` if unauth) | System | ✓ | ✓ | ✓ | ✓ |
| **Dashboard** | `/dashboard` | LEARN | ✓ | ✓ | ✓ | Redirects to `/login` |
| **Knowledge Bank** | `/knowledge` | LEARN | ✓ | ✓ | ✓ | ✓ (Approved Only) |
| **Quizzes** | `/quiz` | LEARN | ✓ | ✓ | ✓ | Redirects to `/login` |
| **Progress** | `/progress` | LEARN | ✓ | ✓ | ✓ | Redirects to `/login` |
| **Ask WFM** | `/` | WORK | ✓ | ✓ | ✓ | ✓ |
| **Calculators** | `/calculators` | WORK | ✓ | ✓ | ✓ | ✓ |
| **Question Bank** | `/questions` | ADMIN | ✗ | ✓ (Authoring) | ✓ (Review & Approvals) | ✗ |
| **Knowledge Curation**| `/curation` | ADMIN | ✗ | ✗ | ✓ | ✗ |
| **User Administration**| `/admin` | ADMIN | ✗ | ✗ | ✓ | ✗ |
| **User Profile & Sign Out**| `/api/auth/logout` | Session | ✓ | ✓ | ✓ | Shows "Sign In" |

---

## 3. Navigation Header Specification

### 3.1 Layout Structure
The topbar header follows a standard responsive layout:
```html
<header class="topbar">
  <!-- Brand & Home -->
  <a class="brand-link" href="/dashboard">
    <div class="brand-mark" aria-hidden="true">W</div>
    <div class="brand-text">
      <span class="brand-title">WFM Platform</span>
      <span class="brand-subtitle">Internal CoE Knowledge</span>
    </div>
  </a>

  <!-- Primary Navigation Links -->
  <nav class="main-nav" aria-label="Primary Navigation">
    <div class="nav-group learn-group">
      <span class="nav-group-label">LEARN</span>
      <a class="nav-link" href="/dashboard">Dashboard</a>
      <a class="nav-link" href="/knowledge">Knowledge Bank</a>
      <a class="nav-link" href="/quiz">Quizzes</a>
      <a class="nav-link" href="/progress">Progress</a>
    </div>

    <div class="nav-divider" aria-hidden="true"></div>

    <div class="nav-group work-group">
      <span class="nav-group-label">WORK</span>
      <a class="nav-link" href="/">Ask WFM</a>
      <a class="nav-link" href="/calculators">Calculators</a>
    </div>

    <div class="nav-group admin-group" id="admin-nav-group" hidden>
      <span class="nav-group-label">ADMIN</span>
      <a class="nav-link" href="/curation" id="nav-curation" hidden>Curation</a>
      <a class="nav-link" href="/questions" id="nav-questions" hidden>Question Bank</a>
      <a class="nav-link" href="/admin" id="nav-admin" hidden>Users</a>
    </div>
  </nav>

  <!-- Status Pill & User Widget -->
  <div class="topbar-right">
    <div class="approval-pill" title="All answers, practice questions, and knowledge are source-grounded">
      <span class="status-dot"></span> Approved only
    </div>
    <div class="auth-nav-widget">
      <!-- Injected by auth_nav.js: User Name, Role Badge, Sign In/Out button -->
    </div>
  </div>
</header>
```

### 3.2 Active Link State
`auth_nav.js` highlights the current active link by inspecting `window.location.pathname`. The active link receives the `.active` class and `aria-current="page"`.

### 3.3 Mobile Responsive Drawer
On viewports `<900px`, the primary navigation collapses into a hamburger menu button. When toggled, a sliding drawer presents the organized LEARN, WORK, and ADMIN sections with 44px touch targets.

---

## 4. Subsystem Integration Links

The navigation model ensures that users are never stuck in dead ends:
1. **From Ask WFM (`/`):** Responses include context buttons:
   - *Open Knowledge Article* → `/knowledge?id={knowledge_version_id}`
   - *Practice this Topic* → `/quiz?topic={primary_topic}`
   - *Run Calculator* → `/calculators?calc={calculation_key}`
2. **From Knowledge Bank (`/knowledge`):** Article detail drawers include:
   - *Ask WFM about this* → `/?q=What is {title}?`
   - *Practice this topic* → `/quiz?topic={topic}`
3. **From Quiz Results (`/quiz`):** Incorrect answer reviews include:
   - *Review Knowledge Article* → `/knowledge?id={source_knowledge_version_id}`
   - *Track Topic Mastery* → `/progress`
4. **From Progress (`/progress`):** Weakest topics card includes:
   - *Practice Now* → `/quiz?topic={weakest_topic}`
   - *Study Material* → `/knowledge?topic={weakest_topic}`
