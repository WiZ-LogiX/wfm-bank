// Dashboard Controller: Loads user learning stats, next actions, and admin queues

(function() {
  "use strict";

  const $ = (id) => document.getElementById(id);

  async function loadDashboard() {
    try {
      const res = await fetch('/api/dashboard');
      if (res.status === 401) {
        window.location.href = '/login?next=/dashboard';
        return;
      }
      if (!res.ok) throw new Error('Failed to load dashboard data');
      const data = await res.json();

      const user = window.wfmAuth?.user || {};
      const learning = data.learning || {};
      const admin = data.admin;

      // Personalized greeting
      if (user.display_name || user.username) {
        $('greeting-title').textContent = `Welcome back, ${user.display_name || user.username}`;
      }

      // Metrics Strip
      $('stat-quizzes-completed').textContent = learning.quizzes_completed || 0;
      $('stat-avg-score').textContent = `${learning.average_score || 0}%`;

      if (learning.weakest_topic) {
        $('stat-weakest-topic').textContent = learning.weakest_topic;
        $('stat-weakest-topic').style.color = '#dc2626';
      } else {
        $('stat-weakest-topic').textContent = 'None yet';
        $('stat-weakest-topic').style.color = 'var(--muted)';
      }

      if (learning.strongest_topic) {
        $('stat-strongest-topic').textContent = learning.strongest_topic;
        $('stat-strongest-topic').style.color = '#16a34a';
      } else {
        $('stat-strongest-topic').textContent = 'None yet';
        $('stat-strongest-topic').style.color = 'var(--muted)';
      }

      // Recommendation Card
      if (learning.weakest_topic && learning.average_score < 80) {
        $('rec-title').textContent = `Strengthen Competence: ${learning.weakest_topic}`;
        $('rec-message').textContent = `Your current average in ${learning.weakest_topic} is below 80%. Reinforce foundational concepts with a 5-question targeted quiz.`;
        $('rec-btn').href = `/quiz?topic=${encodeURIComponent(learning.weakest_topic)}`;
        $('rec-btn').textContent = `Practice ${learning.weakest_topic} ↗`;
      } else if (learning.quizzes_completed > 0) {
        $('rec-title').textContent = `Keep Up the Momentum!`;
        $('rec-message').textContent = `You have completed ${learning.quizzes_completed} quiz${learning.quizzes_completed === 1 ? '' : 'zes'} with an overall average of ${learning.average_score}%. Explore new topics or test advanced scenarios.`;
        $('rec-btn').href = `/quiz`;
        $('rec-btn').textContent = `Take Another Quiz ↗`;
      } else {
        $('rec-title').textContent = `Establish Your WFM Baseline`;
        $('rec-message').textContent = `Take your first practice quiz in Workload & Contact Metrics to identify knowledge strengths and areas for growth.`;
        $('rec-btn').href = `/quiz?topic=workload-and-contact-metrics`;
        $('rec-btn').textContent = `Start Practice Quiz ↗`;
      }

      // Recent Quizzes
      const recentContainer = $('recent-quizzes-list');
      const attempts = learning.recent_quizzes || [];
      if (attempts.length === 0) {
        recentContainer.innerHTML = '<p class="muted">No quiz attempts recorded yet. Start a quiz to track your knowledge retention!</p>';
      } else {
        recentContainer.replaceChildren();
        attempts.forEach(att => {
          const item = document.createElement('div');
          item.style.display = 'flex';
          item.style.justifyContent = 'space-between';
          item.style.alignItems = 'center';
          item.style.padding = '10px 0';
          item.style.borderBottom = '1px solid var(--line)';

          const left = document.createElement('div');
          const topicName = document.createElement('strong');
          topicName.style.fontSize = '13px';
          topicName.textContent = att.topic || 'All Topics';
          const meta = document.createElement('div');
          meta.className = 'muted';
          meta.style.fontSize = '11px';
          const dateStr = att.submitted_at ? new Date(att.submitted_at).toLocaleDateString() : 'In Progress';
          meta.textContent = `${att.total_questions || att.requested_count} questions · ${dateStr}`;
          left.append(topicName, meta);

          const right = document.createElement('div');
          const scoreBadge = document.createElement('span');
          scoreBadge.style.fontSize = '12px';
          scoreBadge.style.fontWeight = '800';
          scoreBadge.style.padding = '3px 8px';
          scoreBadge.style.borderRadius = '6px';

          if (att.status === 'SUBMITTED') {
            const pct = att.score_percent || 0;
            scoreBadge.textContent = `${pct}%`;
            if (pct >= 80) {
              scoreBadge.style.background = '#dcfce7';
              scoreBadge.style.color = '#166534';
            } else if (pct >= 60) {
              scoreBadge.style.background = '#fef9c3';
              scoreBadge.style.color = '#854d0e';
            } else {
              scoreBadge.style.background = '#fee2e2';
              scoreBadge.style.color = '#991b1b';
            }
          } else {
            scoreBadge.textContent = 'In Progress';
            scoreBadge.style.background = '#f1f5f9';
            scoreBadge.style.color = '#475569';
          }
          right.appendChild(scoreBadge);
          item.append(left, right);
          recentContainer.appendChild(item);
        });
      }

      // Admin Queues
      if (admin) {
        $('admin-queue-card').hidden = false;
        $('admin-pending-curation').textContent = `${admin.pending_knowledge_reviews || 0} pending`;
        $('admin-pending-questions').textContent = `${admin.pending_question_reviews || 0} pending`;
        $('admin-total-users').textContent = `${admin.total_users || 0} users`;
      }
    } catch (err) {
      console.error('Error loading dashboard:', err);
    }
  }

  document.addEventListener('DOMContentLoaded', loadDashboard);
})();
