// Progress Controller: Loads topic accuracy, strengths, weaknesses, and attempt history

(function() {
  "use strict";

  const $ = (id) => document.getElementById(id);

  function formatTopic(str) {
    if (!str) return 'All Topics';
    return str.split('-').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
  }

  async function loadProgress() {
    try {
      const [perfRes, histRes] = await Promise.all([
        fetch('/api/users/me/quiz-performance'),
        fetch('/api/users/me/quiz-history?limit=50')
      ]);

      if (perfRes.status === 401 || histRes.status === 401) {
        window.location.href = '/login?next=/progress';
        return;
      }

      const performance = await perfRes.json();
      const history = await histRes.json();

      const topics = performance.topics || [];
      const attempts = history.attempts || [];

      // Summary calculations
      const completed = attempts.filter(a => a.status === 'SUBMITTED');
      let totalQuestions = 0;
      let totalCorrect = 0;

      topics.forEach(t => {
        totalQuestions += t.questions_answered || 0;
        totalCorrect += t.correct_answers || 0;
      });

      const avgAccuracy = totalQuestions > 0 ? Math.round((totalCorrect / totalQuestions) * 100) : 0;

      $('prog-completed').textContent = completed.length;
      $('prog-avg-score').textContent = `${avgAccuracy}%`;
      $('prog-questions-answered').textContent = totalQuestions;
      $('prog-topics-count').textContent = topics.length;

      // Strongest and Weakest
      if (topics.length > 0) {
        const sorted = [...topics].sort((a, b) => (a.accuracy_percent || 0) - (b.accuracy_percent || 0));
        const weakest = sorted[0];
        const strongest = sorted[sorted.length - 1];

        $('strongest-name').textContent = `${formatTopic(strongest.topic)} (${strongest.accuracy_percent}%)`;
        $('strongest-desc').textContent = `${strongest.correct_answers} of ${strongest.questions_answered} correct across ${strongest.attempts} attempt${strongest.attempts === 1 ? '' : 's'}.`;

        $('weakest-name').textContent = `${formatTopic(weakest.topic)} (${weakest.accuracy_percent}%)`;
        $('weakest-desc').textContent = `${weakest.correct_answers} of ${weakest.questions_answered} correct. Focus practice here to lift your average.`;
        $('weakest-practice-btn').hidden = false;
        $('weakest-practice-btn').href = `/quiz?topic=${encodeURIComponent(weakest.topic)}`;
      }

      // Topic Breakdown List
      const breakdownEl = $('topic-breakdown-list');
      if (topics.length === 0) {
        breakdownEl.innerHTML = '<p class="muted">No topic attempts recorded yet. Start a quiz to build your mastery profile!</p>';
      } else {
        breakdownEl.replaceChildren();
        topics.forEach(t => {
          const card = document.createElement('div');
          card.className = 'topic-progress-card';

          const header = document.createElement('div');
          header.className = 'topic-header';
          const name = document.createElement('span');
          name.className = 'topic-name';
          name.textContent = formatTopic(t.topic);

          const acc = document.createElement('span');
          acc.className = 'topic-acc';
          const pct = Math.round(t.accuracy_percent || 0);
          acc.textContent = `${pct}%`;
          acc.style.color = pct >= 80 ? '#16a34a' : (pct >= 60 ? '#ca8a04' : '#dc2626');

          header.append(name, acc);

          const barWrap = document.createElement('div');
          barWrap.className = 'progress-bar-wrap';
          const barFill = document.createElement('div');
          barFill.className = 'progress-bar-fill';
          barFill.style.width = `${pct}%`;
          barFill.style.background = pct >= 80 ? '#22c55e' : (pct >= 60 ? '#eab308' : '#ef4444');
          barWrap.appendChild(barFill);

          const meta = document.createElement('div');
          meta.className = 'topic-meta';
          meta.innerHTML = `<span>${t.correct_answers} of ${t.questions_answered} questions correct · ${t.attempts} quiz attempt${t.attempts === 1 ? '' : 's'}</span>`;

          const practiceLink = document.createElement('a');
          practiceLink.className = 'action-btn practice';
          practiceLink.href = `/quiz?topic=${encodeURIComponent(t.topic)}`;
          practiceLink.textContent = 'Practice ↗';
          meta.appendChild(practiceLink);

          card.append(header, barWrap, meta);
          breakdownEl.appendChild(card);
        });
      }

      // Cognitive Levels Breakdown
      const cogBreakdownEl = $('cognitive-breakdown-list');
      const cogLevels = performance.cognitive_levels || [];
      if (cogBreakdownEl) {
        if (cogLevels.length === 0) {
          cogBreakdownEl.innerHTML = '<p class="muted">No cognitive level data available yet.</p>';
        } else {
          cogBreakdownEl.replaceChildren();
          const allLevels = ['RECALL', 'UNDERSTAND', 'APPLY', 'ANALYZE', 'DECIDE'];
          // Ensure all 5 levels are represented or display reported ones
          const cogMap = new Map(cogLevels.map(c => [c.cognitive_level, c]));
          allLevels.forEach(level => {
            const data = cogMap.get(level) || { cognitive_level: level, questions_answered: 0, correct_answers: 0, accuracy_percent: 0 };
            const card = document.createElement('div');
            card.className = 'topic-progress-card';
            card.style.margin = '0';

            const header = document.createElement('div');
            header.className = 'topic-header';
            const name = document.createElement('span');
            name.className = 'topic-name';
            name.textContent = level;

            const acc = document.createElement('span');
            acc.className = 'topic-acc';
            const pct = Math.round(data.accuracy_percent || 0);
            acc.textContent = data.questions_answered > 0 ? `${pct}%` : '—';
            acc.style.color = data.questions_answered === 0 ? 'var(--muted)' : (pct >= 80 ? '#16a34a' : (pct >= 60 ? '#ca8a04' : '#dc2626'));

            header.append(name, acc);

            const barWrap = document.createElement('div');
            barWrap.className = 'progress-bar-wrap';
            const barFill = document.createElement('div');
            barFill.className = 'progress-bar-fill';
            barFill.style.width = `${pct}%`;
            barFill.style.background = pct >= 80 ? '#22c55e' : (pct >= 60 ? '#eab308' : '#ef4444');
            barWrap.appendChild(barFill);

            const meta = document.createElement('div');
            meta.className = 'topic-meta';
            meta.innerHTML = `<span>${data.correct_answers} / ${data.questions_answered} answered</span>`;

            card.append(header, barWrap, meta);
            cogBreakdownEl.appendChild(card);
          });
        }
      }

      // History Table
      const tbody = $('history-table-body');
      if (attempts.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="muted" style="text-align:center; padding: 24px;">No quiz attempts recorded yet.</td></tr>';
      } else {
        tbody.replaceChildren();
        attempts.forEach(att => {
          const tr = document.createElement('tr');

          const dateTd = document.createElement('td');
          dateTd.textContent = att.submitted_at ? new Date(att.submitted_at).toLocaleDateString() : (att.started_at ? new Date(att.started_at).toLocaleDateString() : '—');

          const topicTd = document.createElement('td');
          topicTd.innerHTML = `<strong>${formatTopic(att.topic)}</strong>`;

          const diffTd = document.createElement('td');
          diffTd.textContent = att.difficulty || 'Mixed';

          const countTd = document.createElement('td');
          countTd.textContent = att.total_questions || att.requested_count || '—';

          const scoreTd = document.createElement('td');
          if (att.status === 'SUBMITTED') {
            const score = att.score_percent !== undefined ? `${Math.round(att.score_percent)}%` : '—';
            scoreTd.innerHTML = `<strong>${score}</strong> <span class="muted" style="font-size: 11px;">(${att.correct_count || 0}/${att.total_questions || 0})</span>`;
          } else {
            scoreTd.textContent = '—';
          }

          const statusTd = document.createElement('td');
          const statusBadge = document.createElement('span');
          statusBadge.style.fontSize = '10px';
          statusBadge.style.fontWeight = '800';
          statusBadge.style.padding = '2px 6px';
          statusBadge.style.borderRadius = '4px';
          if (att.status === 'SUBMITTED') {
            statusBadge.style.background = '#dcfce7';
            statusBadge.style.color = '#166534';
            statusBadge.textContent = 'SUBMITTED';
          } else {
            statusBadge.style.background = '#fef3c7';
            statusBadge.style.color = '#92400e';
            statusBadge.textContent = 'IN PROGRESS';
          }
          statusTd.appendChild(statusBadge);

          const actionTd = document.createElement('td');
          const practiceBtn = document.createElement('a');
          practiceBtn.className = 'action-btn practice';
          practiceBtn.href = `/quiz?topic=${encodeURIComponent(att.topic || '')}`;
          practiceBtn.textContent = 'Retake';
          actionTd.appendChild(practiceBtn);

          tr.append(dateTd, topicTd, diffTd, countTd, scoreTd, statusTd, actionTd);
          tbody.appendChild(tr);
        });
      }

    } catch (err) {
      console.error('Failed to load progress:', err);
    }
  }

  document.addEventListener('DOMContentLoaded', loadProgress);
})();
