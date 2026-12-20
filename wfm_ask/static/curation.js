// Knowledge Curation Console Controller

document.addEventListener('DOMContentLoaded', () => {
  const state = {
    page: 1,
    limit: 50,
    total: 0,
    records: [],
    selectedVersionId: null,
    selectedRecord: null,
  };

  // DOM Elements - Stats
  const statTotal = document.getElementById('stat-total');
  const statApproved = document.getElementById('stat-approved');
  const statInReview = document.getElementById('stat-in-review');
  const statDraft = document.getElementById('stat-draft');
  const statRejected = document.getElementById('stat-rejected');
  const statArchived = document.getElementById('stat-archived');

  // DOM Elements - Filters
  const filterQuery = document.getElementById('filter-query');
  const filterStatus = document.getElementById('filter-status');
  const filterType = document.getElementById('filter-type');
  const filterAuthority = document.getElementById('filter-authority');
  const filterTopic = document.getElementById('filter-topic');
  const filterSource = document.getElementById('filter-source');

  // DOM Elements - List & Pagination
  const curationList = document.getElementById('curation-list');
  const listEmpty = document.getElementById('list-empty');
  const recordsCounter = document.getElementById('records-counter');
  const btnPrevPage = document.getElementById('btn-prev-page');
  const btnNextPage = document.getElementById('btn-next-page');
  const pageIndicator = document.getElementById('page-indicator');

  // DOM Elements - Detail Panel
  const noRecordSelected = document.getElementById('no-record-selected');
  const detailContent = document.getElementById('detail-content');
  const detailEyebrow = document.getElementById('detail-eyebrow');
  const detailTitle = document.getElementById('detail-title');
  const detailStatus = document.getElementById('detail-status');
  const detailTypeTag = document.getElementById('detail-type-tag');
  const detailAuthorityTag = document.getElementById('detail-authority-tag');
  const detailSensitivityTag = document.getElementById('detail-sensitivity-tag');
  const detailStatement = document.getElementById('detail-statement');
  const detailFormulaBlock = document.getElementById('detail-formula-block');
  const detailFormula = document.getElementById('detail-formula');
  const detailExplanationBlock = document.getElementById('detail-explanation-block');
  const detailExplanation = document.getElementById('detail-explanation');

  // DOM Elements - Actions
  const actionActor = document.getElementById('action-actor');
  const actionNotes = document.getElementById('action-notes');
  const btnSubmitReview = document.getElementById('btn-submit-review');
  const btnApprove = document.getElementById('btn-approve');
  const btnReject = document.getElementById('btn-reject');
  const btnArchive = document.getElementById('btn-archive');
  const actionFeedback = document.getElementById('action-feedback');

  // DOM Elements - Provenance
  const provSourcePath = document.getElementById('prov-source-path');
  const provSourceType = document.getElementById('prov-source-type');
  const provAuthority = document.getElementById('prov-authority');
  const provMarkdownFields = document.getElementById('prov-markdown-fields');
  const provHeading = document.getElementById('prov-heading');
  const provLineRange = document.getElementById('prov-line-range');
  const provExcelFields = document.getElementById('prov-excel-fields');
  const provSheet = document.getElementById('prov-sheet');
  const provCellRange = document.getElementById('prov-cell-range');
  const provHash = document.getElementById('prov-hash');
  const detailQualityFlags = document.getElementById('detail-quality-flags');
  const qualityFlagsList = document.getElementById('quality-flags-list');
  const auditTimeline = document.getElementById('audit-timeline');

  // DOM Elements - Modals
  const modalBootstrap = document.getElementById('modal-bootstrap');
  const btnOpenBootstrap = document.getElementById('btn-open-bootstrap');
  const btnCloseBootstrap = document.getElementById('btn-close-bootstrap');
  const btnCancelBootstrap = document.getElementById('btn-cancel-bootstrap');
  const btnConfirmBootstrap = document.getElementById('btn-confirm-bootstrap');
  const bootstrapActor = document.getElementById('bootstrap-actor');
  const bootstrapNotes = document.getElementById('bootstrap-notes');
  const bootstrapConfirmCheck = document.getElementById('bootstrap-confirm-check');
  const bootstrapFeedback = document.getElementById('bootstrap-feedback');

  const modalBulk = document.getElementById('modal-bulk');
  const btnOpenBulk = document.getElementById('btn-open-bulk');
  const btnCloseBulk = document.getElementById('btn-close-bulk');
  const btnCancelBulk = document.getElementById('btn-cancel-bulk');
  const btnConfirmBulk = document.getElementById('btn-confirm-bulk');
  const btnBulkPreview = document.getElementById('btn-bulk-preview');
  const bulkSource = document.getElementById('bulk-source');
  const bulkAuthority = document.getElementById('bulk-authority');
  const bulkType = document.getElementById('bulk-type');
  const bulkTopic = document.getElementById('bulk-topic');
  const bulkPreviewResults = document.getElementById('bulk-preview-results');
  const bulkPreviewSummary = document.getElementById('bulk-preview-summary');
  const bulkPreviewSample = document.getElementById('bulk-preview-sample');
  const bulkActor = document.getElementById('bulk-actor');
  const bulkNotes = document.getElementById('bulk-notes');
  const bulkConfirmCheck = document.getElementById('bulk-confirm-check');
  const bulkFeedback = document.getElementById('bulk-feedback');

  // Debounce helper
  function debounce(fn, delay) {
    let timer = null;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), delay);
    };
  }

  // API Call: Load Stats
  async function loadStats() {
    try {
      const res = await fetch('/api/admin/curation/stats');
      if (!res.ok) return;
      const data = await res.json();
      statTotal.textContent = (data.total || 0).toLocaleString();
      statApproved.textContent = (data.by_status?.APPROVED || 0).toLocaleString();
      statInReview.textContent = (data.by_status?.IN_REVIEW || 0).toLocaleString();
      statDraft.textContent = (data.by_status?.DRAFT || 0).toLocaleString();
      statRejected.textContent = (data.by_status?.REJECTED || 0).toLocaleString();
      statArchived.textContent = (data.by_status?.ARCHIVED || 0).toLocaleString();
    } catch (err) {
      console.error('Failed to load curation stats:', err);
    }
  }

  // API Call: Load Records
  async function loadRecords() {
    curationList.innerHTML = '<p class="empty-state">Loading knowledge records…</p>';
    listEmpty.hidden = true;

    const params = new URLSearchParams();
    if (filterQuery.value.trim()) params.set('q', filterQuery.value.trim());
    if (filterStatus.value) params.set('status', filterStatus.value);
    if (filterType.value) params.set('knowledge_type', filterType.value);
    if (filterAuthority.value) params.set('authority_class', filterAuthority.value);
    if (filterTopic.value.trim()) params.set('topic', filterTopic.value.trim());
    if (filterSource.value.trim()) params.set('source_file', filterSource.value.trim());

    params.set('page', state.page.toString());
    params.set('page_size', state.limit.toString());

    try {
      const res = await fetch(`/api/admin/curation/records?${params.toString()}`);
      if (!res.ok) {
        curationList.innerHTML = '<p class="empty-state">Failed to load records.</p>';
        return;
      }
      const data = await res.json();
      state.records = data.items || [];
      state.total = data.total || 0;

      recordsCounter.textContent = `${state.total.toLocaleString()} records`;
      updatePaginationControls();
      renderRecordList();
    } catch (err) {
      console.error('Failed to load records:', err);
      curationList.innerHTML = '<p class="empty-state">Network error loading records.</p>';
    }
  }

  function updatePaginationControls() {
    const totalPages = Math.max(1, Math.ceil(state.total / state.limit));
    pageIndicator.textContent = `Page ${state.page} of ${totalPages}`;
    btnPrevPage.disabled = state.page <= 1;
    btnNextPage.disabled = state.page >= totalPages;
  }

  function renderRecordList() {
    if (state.records.length === 0) {
      curationList.innerHTML = '';
      listEmpty.hidden = false;
      return;
    }
    listEmpty.hidden = true;

    curationList.innerHTML = state.records.map(rec => {
      const isSelected = rec.knowledge_version_id === state.selectedVersionId;
      const statusClass = (rec.lifecycle_status || 'draft').toLowerCase();
      const title = rec.canonical_key || rec.title || 'Untitled Record';
      const snippet = rec.statement || rec.content || '';
      const source = rec.source_file || rec.provenance?.document_path || '';
      const flags = rec.source_quality_flags || [];

      return `
        <article class="curation-card ${isSelected ? 'selected' : ''}" data-version-id="${rec.knowledge_version_id}">
          <div class="curation-card-header">
            <h3 class="curation-card-title">${escapeHtml(title)}</h3>
            <span class="status-pill ${statusClass}">${escapeHtml(rec.lifecycle_status)}</span>
          </div>
          <div class="curation-card-meta">
            <span class="badge-tag type">${escapeHtml(rec.knowledge_type || 'KNOWLEDGE')}</span>
            <span class="badge-tag authority">${escapeHtml(rec.authority_class || 'LOCAL')}</span>
            ${flags.length > 0 ? `<span class="badge-tag flag">&#x26A0; ${flags.length} flag${flags.length > 1 ? 's' : ''}</span>` : ''}
          </div>
          <div class="curation-card-snippet">${escapeHtml(snippet)}</div>
          <div class="curation-card-source">${escapeHtml(source)}</div>
        </article>
      `;
    }).join('');

    // Attach click listeners to cards
    curationList.querySelectorAll('.curation-card').forEach(card => {
      card.addEventListener('click', () => {
        const versionId = card.getAttribute('data-version-id');
        selectRecord(versionId);
      });
    });
  }

  // Select and load record details
  async function selectRecord(versionId) {
    state.selectedVersionId = versionId;

    // Highlight card
    curationList.querySelectorAll('.curation-card').forEach(c => {
      c.classList.toggle('selected', c.getAttribute('data-version-id') === versionId);
    });

    try {
      const res = await fetch(`/api/admin/curation/records/${encodeURIComponent(versionId)}`);
      if (!res.ok) return;
      const record = await res.json();
      state.selectedRecord = record;
      renderRecordDetail(record);
      loadRecordAudit(versionId);
    } catch (err) {
      console.error('Failed to load record details:', err);
    }
  }

  function renderRecordDetail(record) {
    noRecordSelected.hidden = true;
    detailContent.hidden = false;
    actionFeedback.hidden = true;

    detailEyebrow.textContent = `Version: ${record.knowledge_version_id}`;
    detailTitle.textContent = record.canonical_key || record.title || 'Untitled Record';

    const status = record.lifecycle_status || 'DRAFT';
    detailStatus.textContent = status;
    detailStatus.className = `workflow-status ${status.toLowerCase()}`;

    detailTypeTag.textContent = record.knowledge_type || 'UNKNOWN';
    detailAuthorityTag.textContent = record.authority_class || 'LOCAL';
    detailSensitivityTag.textContent = record.sensitivity || 'NORMAL_USER';

    detailStatement.textContent = record.normalized_content || record.summary || '';

    const contentMeta = record.content_metadata || {};
    if (record.formula || contentMeta.formula) {
      detailFormulaBlock.hidden = false;
      detailFormula.textContent = record.formula || contentMeta.formula;
    } else {
      detailFormulaBlock.hidden = true;
    }

    if (record.explanation || contentMeta.explanation) {
      detailExplanationBlock.hidden = false;
      detailExplanation.textContent = record.explanation || contentMeta.explanation;
    } else {
      detailExplanationBlock.hidden = true;
    }

    // Provenance Display: the API returns a list of source entries.
    const provList = Array.isArray(record.provenance) ? record.provenance : [];
    const prov = provList[0] || {};
    provSourcePath.textContent = prov.source_file || '--';
    provSourceType.textContent = prov.source_type || '--';
    provAuthority.textContent = record.authority_class || '--';
    provHash.textContent = record.content_hash || record.knowledge_version_id || '--';

    if (prov.source_type === 'XLSX' || prov.sheet_name || prov.range_reference || prov.cell_reference) {
      provMarkdownFields.hidden = true;
      provExcelFields.hidden = false;
      provSheet.textContent = prov.sheet_name || '--';
      provCellRange.textContent = prov.range_reference || prov.cell_reference || (prov.row_number ? `Row ${prov.row_number}` : '--');
    } else {
      provExcelFields.hidden = true;
      provMarkdownFields.hidden = false;
      provHeading.textContent = prov.section_path || '--';
      provLineRange.textContent = prov.line_start ? `Lines ${prov.line_start}-${prov.line_end ?? prov.line_start}` : '--';
    }

    // Quality Flags
    const flags = record.source_quality_flags || record.quality_flags || [];
    if (flags.length > 0) {
      detailQualityFlags.hidden = false;
      qualityFlagsList.innerHTML = flags.map(f => `<li>${escapeHtml(f)}</li>`).join('');
    } else {
      detailQualityFlags.hidden = true;
    }

    // Adjust button states based on lifecycle status
    btnSubmitReview.disabled = (status === 'IN_REVIEW' || status === 'APPROVED');
    btnApprove.disabled = (status === 'APPROVED');
    btnReject.disabled = (status === 'REJECTED');
    btnArchive.disabled = (status === 'ARCHIVED');
  }

  async function loadRecordAudit(versionId) {
    auditTimeline.innerHTML = '<p class="empty-state">Loading governance history…</p>';
    try {
      const res = await fetch(`/api/admin/curation/audit?knowledge_version_id=${encodeURIComponent(versionId)}`);
      if (!res.ok) {
        auditTimeline.innerHTML = '<p class="empty-state">No governance transitions recorded.</p>';
        return;
      }
      const data = await res.json();
      const items = data.items || [];
      if (items.length === 0) {
        auditTimeline.innerHTML = '<p class="empty-state">No governance transitions recorded yet.</p>';
        return;
      }

      auditTimeline.innerHTML = items.map(entry => `
        <div class="audit-entry">
          <div class="audit-header">
            <span class="audit-actor">${escapeHtml(entry.actor || 'system')}</span>
            <span class="audit-timestamp">${escapeHtml(entry.timestamp || '')}</span>
          </div>
          <div class="audit-transition">
            ${escapeHtml(entry.from_status || 'UNKNOWN')} &rarr; <strong>${escapeHtml(entry.to_status)}</strong>
          </div>
          ${entry.notes ? `<div class="audit-notes">&ldquo;${escapeHtml(entry.notes)}&rdquo;</div>` : ''}
        </div>
      `).join('');
    } catch (err) {
      console.error('Failed to load audit history:', err);
      auditTimeline.innerHTML = '<p class="empty-state">Error loading audit history.</p>';
    }
  }

  // Lifecycle Action Execution
  async function executeAction(action) {
    if (!state.selectedVersionId) return;
    const actor = actionActor.value.trim() || 'curator';
    const notes = actionNotes.value.trim();

    actionFeedback.hidden = false;
    actionFeedback.className = 'action-feedback';
    actionFeedback.textContent = 'Submitting transition…';

    try {
      const res = await fetch(`/api/admin/curation/records/${encodeURIComponent(state.selectedVersionId)}/${action}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ actor, notes })
      });

      const data = await res.json();
      if (!res.ok) {
        actionFeedback.className = 'action-feedback error';
        actionFeedback.textContent = data.message || data.error || 'Action failed.';
        return;
      }

      actionFeedback.className = 'action-feedback success';
      actionFeedback.textContent = `Record successfully updated to ${data.lifecycle_status}.`;

      // Refresh stats, record details, and list
      loadStats();
      selectRecord(state.selectedVersionId);
      // Update item in local records array
      const item = state.records.find(r => r.knowledge_version_id === state.selectedVersionId);
      if (item) {
        item.lifecycle_status = data.lifecycle_status;
        item.approval_status = data.approval_status;
        renderRecordList();
      }
    } catch (err) {
      actionFeedback.className = 'action-feedback error';
      actionFeedback.textContent = 'Network error executing transition.';
    }
  }

  // Modal: Bootstrap Standards Handlers
  btnOpenBootstrap.addEventListener('click', () => {
    modalBootstrap.hidden = false;
    bootstrapConfirmCheck.checked = false;
    btnConfirmBootstrap.disabled = true;
    bootstrapFeedback.hidden = true;
  });

  btnCloseBootstrap.addEventListener('click', () => modalBootstrap.hidden = true);
  btnCancelBootstrap.addEventListener('click', () => modalBootstrap.hidden = true);

  bootstrapConfirmCheck.addEventListener('change', () => {
    btnConfirmBootstrap.disabled = !bootstrapConfirmCheck.checked;
  });

  btnConfirmBootstrap.addEventListener('click', async () => {
    const actor = bootstrapActor.value.trim() || 'bootstrap_admin';
    const notes = bootstrapNotes.value.trim();

    btnConfirmBootstrap.disabled = true;
    bootstrapFeedback.hidden = false;
    bootstrapFeedback.className = 'action-feedback';
    bootstrapFeedback.textContent = 'Executing deterministic bootstrap of foundational standards…';

    try {
      const res = await fetch('/api/admin/curation/bootstrap', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ actor, notes, confirm: true })
      });

      const data = await res.json();
      if (!res.ok) {
        bootstrapFeedback.className = 'action-feedback error';
        bootstrapFeedback.textContent = data.message || data.error || 'Bootstrap failed.';
        btnConfirmBootstrap.disabled = false;
        return;
      }

      bootstrapFeedback.className = 'action-feedback success';
      bootstrapFeedback.textContent = `Bootstrap complete! Approved ${data.approved_count} foundational global standard records.`;

      setTimeout(() => {
        modalBootstrap.hidden = true;
        loadStats();
        loadRecords();
        if (state.selectedVersionId) selectRecord(state.selectedVersionId);
      }, 1500);
    } catch (err) {
      bootstrapFeedback.className = 'action-feedback error';
      bootstrapFeedback.textContent = 'Network error during bootstrap.';
      btnConfirmBootstrap.disabled = false;
    }
  });

  // Modal: Bulk Approve Handlers
  btnOpenBulk.addEventListener('click', () => {
    modalBulk.hidden = false;
    bulkConfirmCheck.checked = false;
    btnConfirmBulk.disabled = true;
    bulkFeedback.hidden = true;
    bulkPreviewResults.hidden = true;
  });

  btnCloseBulk.addEventListener('click', () => modalBulk.hidden = true);
  btnCancelBulk.addEventListener('click', () => modalBulk.hidden = true);

  btnBulkPreview.addEventListener('click', async () => {
    btnBulkPreview.disabled = true;
    btnBulkPreview.textContent = 'Previewing…';
    bulkFeedback.hidden = true;

    const payload = {
      source_file: bulkSource.value.trim() || undefined,
      authority_class: bulkAuthority.value || undefined,
      knowledge_type: bulkType.value || undefined,
      topic: bulkTopic.value.trim() || undefined,
    };

    try {
      const res = await fetch('/api/admin/curation/bulk/preview', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      btnBulkPreview.disabled = false;
      btnBulkPreview.textContent = 'Preview Matching Records';

      if (!res.ok) {
        bulkFeedback.hidden = false;
        bulkFeedback.className = 'action-feedback error';
        bulkFeedback.textContent = data.message || 'Preview failed.';
        return;
      }

      bulkPreviewResults.hidden = false;
      bulkPreviewSummary.textContent = `Found ${data.match_count} candidate records matching criteria.`;
      const sample = data.sample || [];
      bulkPreviewSample.innerHTML = sample.map(s => `<li><strong>${escapeHtml(s.canonical_key || s.knowledge_version_id)}</strong> &bull; ${escapeHtml(s.source_file || '')}</li>`).join('');
    } catch (err) {
      btnBulkPreview.disabled = false;
      btnBulkPreview.textContent = 'Preview Matching Records';
      bulkFeedback.hidden = false;
      bulkFeedback.className = 'action-feedback error';
      bulkFeedback.textContent = 'Network error loading preview.';
    }
  });

  bulkConfirmCheck.addEventListener('change', () => {
    btnConfirmBulk.disabled = !bulkConfirmCheck.checked;
  });

  btnConfirmBulk.addEventListener('click', async () => {
    const actor = bulkActor.value.trim() || 'admin';
    const notes = bulkNotes.value.trim();

    const payload = {
      source_file: bulkSource.value.trim() || undefined,
      authority_class: bulkAuthority.value || undefined,
      knowledge_type: bulkType.value || undefined,
      topic: bulkTopic.value.trim() || undefined,
      actor,
      notes,
      confirm: true,
    };

    btnConfirmBulk.disabled = true;
    bulkFeedback.hidden = false;
    bulkFeedback.className = 'action-feedback';
    bulkFeedback.textContent = 'Executing bulk approval…';

    try {
      const res = await fetch('/api/admin/curation/bulk/approve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!res.ok) {
        bulkFeedback.className = 'action-feedback error';
        bulkFeedback.textContent = data.message || data.error || 'Bulk approval failed.';
        btnConfirmBulk.disabled = false;
        return;
      }

      bulkFeedback.className = 'action-feedback success';
      bulkFeedback.textContent = `Bulk approval complete! Approved ${data.approved_count} records.`;

      setTimeout(() => {
        modalBulk.hidden = true;
        loadStats();
        loadRecords();
        if (state.selectedVersionId) selectRecord(state.selectedVersionId);
      }, 1500);
    } catch (err) {
      bulkFeedback.className = 'action-feedback error';
      bulkFeedback.textContent = 'Network error during bulk approval.';
      btnConfirmBulk.disabled = false;
    }
  });

  // Action Buttons
  btnSubmitReview.addEventListener('click', () => executeAction('submit'));
  btnApprove.addEventListener('click', () => executeAction('approve'));
  btnReject.addEventListener('click', () => executeAction('reject'));
  btnArchive.addEventListener('click', () => executeAction('archive'));

  // Filter Event Listeners
  const onFilterChange = () => {
    state.page = 1;
    loadRecords();
  };

  filterQuery.addEventListener('input', debounce(onFilterChange, 300));
  filterStatus.addEventListener('change', onFilterChange);
  filterType.addEventListener('change', onFilterChange);
  filterAuthority.addEventListener('change', onFilterChange);
  filterTopic.addEventListener('input', debounce(onFilterChange, 300));
  filterSource.addEventListener('input', debounce(onFilterChange, 300));

  // Pagination Event Listeners
  btnPrevPage.addEventListener('click', () => {
    if (state.page > 1) {
      state.page--;
      loadRecords();
    }
  });

  btnNextPage.addEventListener('click', () => {
    const totalPages = Math.max(1, Math.ceil(state.total / state.limit));
    if (state.page < totalPages) {
      state.page++;
      loadRecords();
    }
  });

  // Escape HTML utility
  function escapeHtml(str) {
    if (str == null) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  // Initial Load
  loadStats();
  loadRecords();
});
