// Knowledge Bank Controller: Browsing, Search, Topic Filtering, and Provenance Modal

(function() {
  "use strict";

  const $ = (id) => document.getElementById(id);
  let currentTopic = "";
  let currentQuery = "";
  let debounceTimeout = null;

  async function fetchKnowledge(params = {}) {
    const query = new URLSearchParams(params);
    const res = await fetch(`/api/knowledge?${query.toString()}`);
    if (res.status === 401) {
      window.location.href = `/login?next=${encodeURIComponent(window.location.pathname + window.location.search)}`;
      return null;
    }
    if (!res.ok) throw new Error("Failed to load knowledge records");
    return res.json();
  }

  function renderTopicPills(topics) {
    const container = $('topic-pills-container');
    container.replaceChildren();

    const allBtn = document.createElement('button');
    allBtn.type = 'button';
    allBtn.className = 'topic-pill' + (currentTopic === '' ? ' active' : '');
    allBtn.textContent = 'All Approved Topics';
    allBtn.onclick = () => {
      currentTopic = '';
      updatePillsActive();
      loadRecords();
    };
    container.appendChild(allBtn);

    topics.forEach(t => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'topic-pill' + (currentTopic === t ? ' active' : '');
      btn.textContent = formatTopicName(t);
      btn.dataset.topic = t;
      btn.onclick = () => {
        currentTopic = t;
        updatePillsActive();
        loadRecords();
      };
      container.appendChild(btn);
    });
  }

  function updatePillsActive() {
    const pills = document.querySelectorAll('.topic-pill');
    pills.forEach(p => {
      if ((p.dataset.topic || '') === currentTopic) {
        p.classList.add('active');
      } else {
        p.classList.remove('active');
      }
    });
  }

  function formatTopicName(str) {
    if (!str) return 'General';
    return str.split('-').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
  }

  function renderRecords(items) {
    const grid = $('records-grid');
    const stateBox = $('kb-state-box');
    grid.replaceChildren();

    if (!items || items.length === 0) {
      grid.style.display = 'none';
      stateBox.hidden = false;
      $('kb-state-title').textContent = currentQuery ? `No records matching "${currentQuery}"` : 'No Approved Records Found';
      $('kb-state-reason').textContent = currentTopic ? `No approved standards currently exist under the "${formatTopicName(currentTopic)}" category with your search filters.` : 'No approved knowledge records were found.';
      return;
    }

    grid.style.display = 'grid';
    stateBox.hidden = true;

    items.forEach(item => {
      const card = document.createElement('article');
      card.className = 'kb-card';
      card.tabIndex = 0;
      card.setAttribute('role', 'button');
      card.setAttribute('aria-label', `View details for ${item.title || 'Knowledge Record'}`);

      const header = document.createElement('div');
      header.className = 'kb-card-header';
      const topicSpan = document.createElement('span');
      topicSpan.className = 'eyebrow';
      topicSpan.textContent = formatTopicName(item.primary_topic);
      const typeBadge = document.createElement('span');
      typeBadge.className = 'kb-type-badge';
      typeBadge.textContent = item.knowledge_type || 'CONCEPT';
      header.append(topicSpan, typeBadge);

      const title = document.createElement('h3');
      title.textContent = item.title || 'Institutional Standard';

      const excerpt = document.createElement('p');
      excerpt.className = 'kb-card-excerpt';
      excerpt.textContent = item.content_preview || 'Approved WFM institutional standard.';

      const footer = document.createElement('div');
      footer.className = 'kb-card-footer';
      const sourceFile = item.provenance && item.provenance[0] ? item.provenance[0].source_file : 'Verified source';
      const sourceSpan = document.createElement('span');
      sourceSpan.className = 'kb-source-tag';
      sourceSpan.innerHTML = `📄 ${sourceFile}`;

      const openPrompt = document.createElement('span');
      openPrompt.style.fontWeight = '700';
      openPrompt.style.color = 'var(--teal-dark)';
      openPrompt.textContent = 'View Details →';

      footer.append(sourceSpan, openPrompt);

      card.append(header, title, excerpt, footer);

      card.onclick = () => openDetailModal(item.knowledge_version_id);
      card.onkeydown = (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          openDetailModal(item.knowledge_version_id);
        }
      };

      grid.appendChild(card);
    });
  }

  async function openDetailModal(versionId) {
    const modal = $('knowledge-detail-modal');
    modal.hidden = false;
    $('modal-content').textContent = 'Loading verified record content…';
    $('modal-provenance').textContent = 'Retrieving provenance…';
    $('modal-related-chips').replaceChildren();

    try {
      const res = await fetch(`/api/knowledge/${encodeURIComponent(versionId)}`);
      if (!res.ok) throw new Error("Could not retrieve knowledge details");
      const record = await res.json();

      $('modal-title').textContent = record.title || 'Institutional Knowledge Record';
      $('modal-type').textContent = record.knowledge_type || 'CONCEPT';
      $('modal-topic').textContent = formatTopicName(record.primary_topic);
      $('modal-content').textContent = record.normalized_content || record.original_content || record.content_preview || 'No content provided.';

      // Provenance details
      const provEl = $('modal-provenance');
      if (record.provenance && record.provenance.length > 0) {
        provEl.replaceChildren();
        record.provenance.forEach(p => {
          const row = document.createElement('div');
          row.style.marginBottom = '4px';
          let loc = '';
          if (p.sheet_name) loc += `Sheet: ${p.sheet_name} `;
          if (p.range_reference) loc += `Range: ${p.range_reference} `;
          if (p.line_start) loc += `Lines: ${p.line_start}–${p.line_end || p.line_start} `;
          if (p.section_path) loc += `Section: ${p.section_path}`;
          row.innerHTML = `<strong>${p.source_file}</strong> ${loc ? `(${loc})` : ''} · <em>${p.source_type || 'Verified Standard'}</em>`;
          provEl.appendChild(row);
        });
      } else {
        provEl.textContent = 'Grounded institutional standard (v24.0.0 Global Reference).';
      }

      // Related Knowledge Chips
      const chipsEl = $('modal-related-chips');
      chipsEl.replaceChildren();
      const related = record.related_records || [];
      if (related.length > 0) {
        related.forEach(r => {
          const chip = document.createElement('button');
          chip.type = 'button';
          chip.className = 'related-chip';
          chip.textContent = `${r.title || 'Related standard'} (${r.knowledge_type || 'CONCEPT'})`;
          chip.onclick = () => openDetailModal(r.knowledge_version_id);
          chipsEl.appendChild(chip);
        });
      } else {
        chipsEl.innerHTML = '<span class="muted" style="font-size: 11px;">No additional related articles indexed under this topic.</span>';
      }

      // Action Buttons
      $('modal-practice-btn').href = `/quiz?topic=${encodeURIComponent(record.primary_topic || '')}`;
      $('modal-ask-btn').href = `/?q=${encodeURIComponent(`What is ${record.title}?`)}`;

    } catch (err) {
      $('modal-content').textContent = `Failed to load record: ${err.message}`;
    }
  }

  function closeModal() {
    $('knowledge-detail-modal').hidden = true;
  }

  async function loadRecords() {
    const params = { page_size: 60 };
    if (currentTopic) params.topic = currentTopic;
    if (currentQuery) params.q = currentQuery;

    try {
      const data = await fetchKnowledge(params);
      if (!data) return;

      if (data.available_topics && $('topic-pills-container').children.length <= 1) {
        renderTopicPills(data.available_topics);
      }
      renderRecords(data.items || data.records || []);
    } catch (err) {
      console.error('Failed to load knowledge:', err);
      renderRecords([]);
    }
  }

  function init() {
    const searchInput = $('kb-search-input');
    const searchBtn = $('kb-search-btn');
    const resetBtn = $('kb-reset-btn');
    const closeBtn = $('modal-close-btn');
    const doneBtn = $('modal-done-btn');
    const modalBackdrop = $('knowledge-detail-modal');

    // Parse URL query params
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get('topic')) currentTopic = urlParams.get('topic');
    if (urlParams.get('q')) {
      currentQuery = urlParams.get('q');
      searchInput.value = currentQuery;
    }

    const versionId = urlParams.get('id') || urlParams.get('version_id');

    searchInput.addEventListener('input', (e) => {
      clearTimeout(debounceTimeout);
      debounceTimeout = setTimeout(() => {
        currentQuery = e.target.value.trim();
        loadRecords();
      }, 300);
    });

    searchBtn.addEventListener('click', () => {
      currentQuery = searchInput.value.trim();
      loadRecords();
    });

    resetBtn.addEventListener('click', () => {
      currentTopic = '';
      currentQuery = '';
      searchInput.value = '';
      updatePillsActive();
      loadRecords();
    });

    closeBtn.addEventListener('click', closeModal);
    doneBtn.addEventListener('click', closeModal);
    modalBackdrop.addEventListener('click', (e) => {
      if (e.target === modalBackdrop) closeModal();
    });

    loadRecords().then(() => {
      if (versionId) openDetailModal(versionId);
    });
  }

  document.addEventListener('DOMContentLoaded', init);
})();
