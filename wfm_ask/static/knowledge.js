// WFM Knowledge Bank Controller: Domain Browser, Faceted Filtering, Canonical Cards & Semantic Relationships

(function() {
  "use strict";

  const $ = (id) => document.getElementById(id);

  // Friendly names for the 25 deterministic calculators
  const CALCULATOR_NAMES = {
    "fte_with_shrinkage": "FTE Requirement with Shrinkage",
    "calculate_base_fte": "Base Un-inflated FTE",
    "headcount_to_fte": "Headcount to FTE Converter",
    "coverage_rate": "Capacity Coverage Rate",
    "calculate_shrinkage_rate": "Shrinkage Rate",
    "apply_shrinkage": "Single-Tier Staffing Inflation",
    "calculate_multi_tier_shrinkage": "Multi-Tier Compound Shrinkage",
    "calculate_erlang_c_metrics": "Erlang C Performance Metrics",
    "erlang_c_staffing": "Erlang C Staffing Solver",
    "calculate_occupancy": "Agent Occupancy",
    "calculate_availability": "Agent Availability",
    "calculate_required_production_hours": "Required Production Hours (Occupancy Cap)",
    "calculate_utilization": "Agent Utilization",
    "calculate_adherence": "Schedule Adherence",
    "calculate_conformance": "Schedule Conformance",
    "calculate_workload": "Comprehensive Workload & Erlangs",
    "calculate_traffic_intensity": "Traffic Intensity (Erlangs)",
    "calculate_effective_aht": "Effective AHT with Concurrency",
    "calculate_direct_cost_pph": "Direct Cost per Paid Present Hour (PPH)",
    "calculate_estimated_gross_margin": "Estimated Gross Margin",
    "calculate_gross_margin_sensitivity": "Gross Margin Sensitivity Modeling",
    "calculate_hourly_waterfall_reverse": "Capacity Waterfall (Gross-to-Net)",
    "calculate_sla": "Service Level Agreement (SLA)",
    "calculate_asa": "Average Speed of Answer (ASA)",
    "calculate_abandonment_rate": "Call Abandonment Rate",
  };

  // Domain metadata (Icons, titles, accent colors)
  const DOMAIN_METADATA = {
    "DOM_FOUNDATIONS": { icon: "🏛️", shortName: "Foundations", name: "WFM Foundations & Strategy" },
    "DOM_GOVERNANCE": { icon: "📜", shortName: "Governance", name: "Governance, Dashboards & Audit" },
    "DOM_FORECASTING": { icon: "📈", shortName: "Forecasting", name: "Forecasting & Demand Analytics" },
    "DOM_COMMERCIAL": { icon: "💰", shortName: "Commercials", name: "Commercial, Billing & Financial WFM" },
    "DOM_SCHEDULING": { icon: "📅", shortName: "Scheduling", name: "Scheduling & Workforce Allocation" },
    "DOM_CAPACITY": { icon: "👥", shortName: "Capacity", name: "Capacity Planning & Resource Supply" },
    "DOM_RTM": { icon: "⏱️", shortName: "Real-Time", name: "Real-Time Management & Intraday" },
    "DOM_WORKLOAD": { icon: "📞", shortName: "Workload", name: "Contact Dynamics & Workload Metrics" },
    "DOM_ROUTING": { icon: "🔀", shortName: "Routing", name: "Routing Strategies & Multi-Skilling" },
    "DOM_VACATION": { icon: "🏖️", shortName: "Vacation", name: "Vacation & Time-Off Governance" },
    "DOM_DATA_ANALYTICS": { icon: "📊", shortName: "Data", name: "Data & Analytics" },
    "DOM_TECH": { icon: "⚙️", shortName: "Technology", name: "Technology, WFM Systems & AI" },
  };

  // State
  let currentDomain = "";
  let currentTopic = "";
  let currentType = "";
  let currentQuery = "";
  let currentPage = 1;
  const pageSize = 30;

  let taxonomyData = null;
  let totalApprovedCount = 1028;
  let debounceTimeout = null;

  // --- API Client ---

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

  // --- Render Domain Tiles ---

  function renderDomainTiles(taxonomy) {
    const grid = $('domains-grid');
    if (!grid) return;
    grid.replaceChildren();

    const domains = taxonomy?.domains || [];
    const totalAll = taxonomy?.total_approved || totalApprovedCount;

    // 1. "All Domains" Tile
    const allTile = document.createElement('div');
    allTile.className = 'domain-tile' + (currentDomain === '' ? ' active' : '');
    allTile.tabIndex = 0;
    allTile.setAttribute('role', 'button');
    allTile.setAttribute('aria-label', `All Domains (${totalAll} verified standards)`);
    allTile.innerHTML = `
      <div class="domain-tile-header">
        <span class="domain-icon">🌐</span>
        <span class="domain-count-badge">${totalAll}</span>
      </div>
      <div class="domain-tile-title">All Domains</div>
    `;
    allTile.onclick = () => selectDomain('');
    allTile.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); selectDomain(''); } };
    grid.appendChild(allTile);

    // 2. Individual Domain Tiles
    domains.forEach(d => {
      const meta = DOMAIN_METADATA[d.domain_key] || { icon: "📁", shortName: d.domain_name, name: d.domain_name };
      const tile = document.createElement('div');
      tile.className = 'domain-tile' + (currentDomain === d.domain_key ? ' active' : '');
      tile.tabIndex = 0;
      tile.setAttribute('role', 'button');
      tile.setAttribute('aria-label', `${meta.name} (${d.record_count} verified standards)`);
      tile.innerHTML = `
        <div class="domain-tile-header">
          <span class="domain-icon">${meta.icon}</span>
          <span class="domain-count-badge">${d.record_count}</span>
        </div>
        <div class="domain-tile-title">${meta.shortName}</div>
      `;
      tile.onclick = () => selectDomain(d.domain_key);
      tile.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); selectDomain(d.domain_key); } };
      grid.appendChild(tile);
    });
  }

  function selectDomain(domainKey) {
    if (currentDomain === domainKey) {
      currentDomain = ''; // Toggle off
    } else {
      currentDomain = domainKey;
    }
    currentTopic = ''; // Reset topic when domain switches
    currentPage = 1;
    updateDomainActiveUI();
    updateTopicPillsForDomain();
    updateActiveFiltersSummary();
    loadRecords();
  }

  function updateDomainActiveUI() {
    const tiles = document.querySelectorAll('.domain-tile');
    tiles.forEach(t => {
      const isAll = !currentDomain && t.querySelector('.domain-tile-title')?.textContent === 'All Domains';
      const isMatch = currentDomain && t.getAttribute('aria-label')?.includes(DOMAIN_METADATA[currentDomain]?.name || currentDomain);
      if (isAll || isMatch) {
        t.classList.add('active');
      } else {
        t.classList.remove('active');
      }
    });
  }

  // --- Render Topic Sub-Filters ---

  function updateTopicPillsForDomain() {
    const container = $('topic-pills-container');
    const heading = $('topics-facet-heading');
    if (!container) return;
    container.replaceChildren();

    let topics = [];
    if (currentDomain && taxonomyData?.domains) {
      const matchedDomain = taxonomyData.domains.find(d => d.domain_key === currentDomain);
      if (matchedDomain) {
        topics = matchedDomain.topics || [];
        if (heading) heading.textContent = `Topics in ${matchedDomain.domain_name}`;
      }
    } else if (taxonomyData?.domains) {
      if (heading) heading.textContent = 'All Available Topics';
      // Aggregate topics across all domains
      const topicMap = new Map();
      taxonomyData.domains.forEach(d => {
        (d.topics || []).forEach(t => {
          const prev = topicMap.get(t.topic_key) || { topic_key: t.topic_key, topic_name: t.topic_name, record_count: 0 };
          prev.record_count += t.record_count;
          topicMap.set(t.topic_key, prev);
        });
      });
      topics = Array.from(topicMap.values()).sort((a, b) => b.record_count - a.record_count);
    }

    // "All Topics" Pill
    const allBtn = document.createElement('button');
    allBtn.type = 'button';
    allBtn.className = 'facet-pill' + (currentTopic === '' ? ' active' : '');
    allBtn.textContent = 'All Topics';
    allBtn.onclick = () => selectTopic('');
    container.appendChild(allBtn);

    // Topic Pills
    topics.forEach(t => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'facet-pill' + (currentTopic === t.topic_key ? ' active' : '');
      btn.innerHTML = `${escapeHtml(t.topic_name)} <span class="pill-count">(${t.record_count})</span>`;
      btn.onclick = () => selectTopic(t.topic_key);
      container.appendChild(btn);
    });
  }

  function selectTopic(topicKey) {
    if (currentTopic === topicKey) {
      currentTopic = '';
    } else {
      currentTopic = topicKey;
    }
    currentPage = 1;
    updateTopicPillUI();
    updateActiveFiltersSummary();
    loadRecords();
  }

  function updateTopicPillUI() {
    const pills = $('topic-pills-container')?.querySelectorAll('.facet-pill') || [];
    pills.forEach((p, idx) => {
      if (idx === 0 && !currentTopic) {
        p.classList.add('active');
      } else if (idx > 0 && p.innerHTML.includes(currentTopic)) {
        p.classList.add('active');
      } else {
        p.classList.remove('active');
      }
    });
  }

  // --- Render Knowledge Type Sub-Filters ---

  function setupTypePills() {
    const container = $('type-pills-container');
    if (!container) return;
    const pills = container.querySelectorAll('.facet-pill');
    pills.forEach(p => {
      p.onclick = () => {
        const typeVal = p.dataset.type || '';
        if (currentType === typeVal) {
          currentType = '';
        } else {
          currentType = typeVal;
        }
        currentPage = 1;
        pills.forEach(other => other.classList.toggle('active', (other.dataset.type || '') === currentType));
        updateActiveFiltersSummary();
        loadRecords();
      };
    });
  }

  // --- Active Filters Summary Bar ---

  function updateActiveFiltersSummary(totalCount = null) {
    const wrap = $('active-chips-wrap');
    const clearLink = $('kb-clear-filters-link');
    if (!wrap) return;

    wrap.replaceChildren();

    // Results Count Label
    const countSpan = document.createElement('span');
    countSpan.id = 'kb-results-count-label';
    if (totalCount !== null) {
      countSpan.textContent = `Showing ${totalCount} verified standard${totalCount === 1 ? '' : 's'}`;
    } else {
      countSpan.textContent = 'Loading verified standards...';
    }
    wrap.appendChild(countSpan);

    const hasFilter = Boolean(currentDomain || currentTopic || currentType || currentQuery);
    if (clearLink) clearLink.hidden = !hasFilter;

    if (currentDomain) {
      const dName = DOMAIN_METADATA[currentDomain]?.shortName || currentDomain;
      wrap.appendChild(createFilterChip(`Domain: ${dName}`, () => selectDomain('')));
    }

    if (currentTopic) {
      const tName = formatSlugName(currentTopic);
      wrap.appendChild(createFilterChip(`Topic: ${tName}`, () => selectTopic('')));
    }

    if (currentType) {
      wrap.appendChild(createFilterChip(`Type: ${currentType}`, () => {
        currentType = '';
        $('type-pills-container')?.querySelectorAll('.facet-pill').forEach(p => {
          p.classList.toggle('active', (p.dataset.type || '') === '');
        });
        currentPage = 1;
        updateActiveFiltersSummary();
        loadRecords();
      }));
    }

    if (currentQuery) {
      wrap.appendChild(createFilterChip(`Search: "${currentQuery}"`, () => {
        currentQuery = '';
        $('kb-search-input').value = '';
        $('kb-search-clear-btn').style.display = 'none';
        currentPage = 1;
        updateActiveFiltersSummary();
        loadRecords();
      }));
    }
  }

  function createFilterChip(text, onRemove) {
    const chip = document.createElement('span');
    chip.className = 'filter-chip';
    chip.textContent = text;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'filter-chip-remove';
    btn.textContent = '✕';
    btn.setAttribute('aria-label', `Remove filter ${text}`);
    btn.onclick = (e) => {
      e.stopPropagation();
      onRemove();
    };
    chip.appendChild(btn);
    return chip;
  }

  // --- Render Canonical Knowledge Cards ---

  function renderRecords(items, totalMatching, totalPages) {
    const grid = $('records-grid');
    const stateBox = $('kb-state-box');
    const paginationBar = $('pagination-bar');
    grid.replaceChildren();

    updateActiveFiltersSummary(totalMatching);

    if (!items || items.length === 0) {
      grid.style.display = 'none';
      stateBox.hidden = false;
      if (paginationBar) paginationBar.hidden = true;

      $('kb-state-title').textContent = currentQuery ? `No records matching "${currentQuery}"` : 'No Approved Records Found';
      let reason = 'No approved standards matched your filter selections.';
      if (currentDomain && currentTopic) {
        reason = `No approved records found under "${formatSlugName(currentTopic)}" in ${DOMAIN_METADATA[currentDomain]?.name || currentDomain}.`;
      } else if (currentDomain) {
        reason = `No approved records found under ${DOMAIN_METADATA[currentDomain]?.name || currentDomain} with your current filters.`;
      }
      $('kb-state-reason').textContent = reason;
      return;
    }

    grid.style.display = 'grid';
    stateBox.hidden = true;

    items.forEach(item => {
      const card = document.createElement('article');
      card.className = 'kb-card';
      card.tabIndex = 0;
      card.setAttribute('role', 'button');
      const title = item.display_title || item.title || 'Institutional Standard';
      card.setAttribute('aria-label', `View details for ${title}`);

      // Top Row: Taxonomy & Knowledge Type
      const topRow = document.createElement('div');
      topRow.className = 'kb-card-top';

      const taxWrap = document.createElement('div');
      taxWrap.className = 'kb-card-taxonomy';

      const domainName = item.domain_name || DOMAIN_METADATA[item.domain]?.name || 'WFM Standard';
      const domainSpan = document.createElement('span');
      domainSpan.className = 'kb-domain-badge';
      domainSpan.textContent = domainName;

      const topicSpan = document.createElement('span');
      topicSpan.className = 'kb-topic-name';
      topicSpan.textContent = item.topic_name || formatSlugName(item.primary_topic || item.topic);

      taxWrap.append(domainSpan, topicSpan);

      const ktype = (item.knowledge_type || 'CONCEPT').toUpperCase();
      const typeBadge = document.createElement('span');
      typeBadge.className = `kb-type-badge ${getTypeBadgeClass(ktype)}`;
      typeBadge.textContent = ktype;

      topRow.append(taxWrap, typeBadge);

      // Title
      const heading = document.createElement('h3');
      heading.textContent = title;

      // Summary
      const summary = document.createElement('p');
      summary.className = 'kb-card-summary';
      summary.textContent = item.summary || item.content_preview || 'Approved WFM institutional standard.';

      // Middle content wrapper
      const midWrap = document.createElement('div');
      midWrap.append(heading, summary);

      // Deterministic Calculator Launcher Banner if connected
      const calcs = item.related_calculators || [];
      if (calcs.length > 0) {
        const primaryCalc = calcs[0];
        const calcName = CALCULATOR_NAMES[primaryCalc] || primaryCalc.replace(/_/g, ' ');
        const calcBanner = document.createElement('div');
        calcBanner.className = 'card-calc-banner';
        calcBanner.innerHTML = `
          <span class="card-calc-label">⚡ Calculator Available</span>
          <a class="card-calc-btn" href="/calculators?calc=${encodeURIComponent(primaryCalc)}" title="Run ${calcName}">Run ${escapeHtml(calcName)} ↗</a>
        `;
        // Prevent clicking the button from opening the modal
        const btn = calcBanner.querySelector('a');
        if (btn) {
          btn.onclick = (e) => e.stopPropagation();
        }
        midWrap.appendChild(calcBanner);
      }

      // Card Footer: Provenance Citation & View prompt
      const footer = document.createElement('div');
      footer.className = 'kb-card-footer';

      let provLabel = 'Verified Standard';
      if (item.provenance && item.provenance.length > 0) {
        const p = item.provenance[0];
        const src = p.source_file || 'Standard';
        if (p.line_start) {
          provLabel = `📄 ${src} (L${p.line_start}–${p.line_end || p.line_start})`;
        } else if (p.sheet_name) {
          provLabel = `📊 ${src} (${p.sheet_name})`;
        } else {
          provLabel = `📄 ${src}`;
        }
      }

      const provSpan = document.createElement('span');
      provSpan.className = 'kb-provenance-cite';
      provSpan.title = provLabel;
      provSpan.textContent = provLabel;

      const viewPrompt = document.createElement('span');
      viewPrompt.className = 'kb-view-prompt';
      viewPrompt.innerHTML = 'View Standard &rarr;';

      footer.append(provSpan, viewPrompt);

      card.append(topRow, midWrap, footer);

      card.onclick = () => openDetailModal(item.knowledge_version_id);
      card.onkeydown = (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          openDetailModal(item.knowledge_version_id);
        }
      };

      grid.appendChild(card);
    });

    renderPagination(currentPage, totalPages, totalMatching);
  }

  function getTypeBadgeClass(type) {
    switch (type) {
      case 'FORMULA': case 'CALCULATION': return 'formula';
      case 'PROCEDURE': case 'PROCESS': return 'procedure';
      case 'DEFINITION': return 'definition';
      case 'METRIC': return 'metric';
      case 'RULE': case 'GOVERNANCE': return 'rule';
      case 'EXAMPLE': case 'WORKED_EXAMPLE': return 'example';
      default: return 'concept';
    }
  }

  // --- Pagination Controls ---

  function renderPagination(page, totalPages, totalCount) {
    const bar = $('pagination-bar');
    if (!bar) return;

    if (totalPages <= 1) {
      bar.hidden = true;
      return;
    }

    bar.hidden = false;
    $('pagination-info').textContent = `Page ${page} of ${totalPages} (${totalCount} standards)`;

    const prevBtn = $('btn-page-prev');
    const nextBtn = $('btn-page-next');

    prevBtn.disabled = page <= 1;
    nextBtn.disabled = page >= totalPages;

    prevBtn.onclick = () => {
      if (currentPage > 1) {
        currentPage--;
        loadRecords();
        window.scrollTo({ top: $('filter-panel')?.offsetTop || 200, behavior: 'smooth' });
      }
    };

    nextBtn.onclick = () => {
      if (currentPage < totalPages) {
        currentPage++;
        loadRecords();
        window.scrollTo({ top: $('filter-panel')?.offsetTop || 200, behavior: 'smooth' });
      }
    };
  }

  // --- Knowledge Detail Modal with Semantic Relationships ---

  async function openDetailModal(versionId) {
    const modal = $('knowledge-detail-modal');
    modal.hidden = false;

    $('modal-title').textContent = 'Loading verified record…';
    $('modal-summary-text').textContent = 'Retrieving summary…';
    $('modal-content').textContent = 'Loading standard content…';
    $('modal-content').className = 'modal-content-box';
    $('modal-provenance').textContent = 'Retrieving provenance…';
    $('modal-related-chips').replaceChildren();
    $('modal-calc-callout').hidden = true;

    try {
      const res = await fetch(`/api/knowledge/${encodeURIComponent(versionId)}`);
      if (!res.ok) throw new Error("Could not retrieve knowledge details");
      const record = await res.json();

      const displayTitle = record.display_title || record.title || 'Institutional Standard';
      const domainName = record.domain_name || DOMAIN_METADATA[record.domain]?.name || 'WFM Foundations & Strategy';
      const topicName = record.topic_name || formatSlugName(record.primary_topic || record.topic);
      const subtopic = record.subtopic ? formatSlugName(record.subtopic) : null;
      const ktype = (record.knowledge_type || 'CONCEPT').toUpperCase();

      // Breadcrumbs & Header
      $('modal-crumb-domain').textContent = domainName;
      $('modal-crumb-topic').textContent = subtopic ? `${topicName} › ${subtopic}` : topicName;
      $('modal-title').textContent = displayTitle;

      const typeEl = $('modal-type');
      typeEl.textContent = ktype;
      typeEl.className = `kb-type-badge ${getTypeBadgeClass(ktype)}`;

      $('modal-authority').textContent = record.authority_class || 'GLOBAL STANDARD';

      // Summary Callout
      const summaryText = record.summary || (record.content_preview ? record.content_preview.slice(0, 200) : 'Institutional standard.');
      $('modal-summary-text').textContent = summaryText;

      // Connected Deterministic Calculator Banner
      const calcs = record.related_calculators || [];
      const calcCallout = $('modal-calc-callout');
      if (calcs.length > 0) {
        const primaryCalc = calcs[0];
        const calcTitle = CALCULATOR_NAMES[primaryCalc] || primaryCalc.replace(/_/g, ' ');
        calcCallout.hidden = false;
        $('modal-calc-title').textContent = `⚡ Interactive Calculator: ${calcTitle}`;
        $('modal-calc-desc').textContent = `Execute verified mathematical models for ${displayTitle} with zero LLM hallucinations.`;
        $('modal-calc-btn').href = `/calculators?calc=${encodeURIComponent(primaryCalc)}`;
      } else {
        calcCallout.hidden = true;
      }

      // Verified Content
      const content = record.normalized_content || record.original_content || record.content_preview || 'No content available.';
      const contentEl = $('modal-content');
      contentEl.textContent = content;
      if (ktype === 'FORMULA' || ktype === 'CALCULATION' || content.includes('=') && content.includes('/')) {
        contentEl.classList.add('formula-mode');
      }

      // Semantic Relationships Network
      const chipsEl = $('modal-related-chips');
      chipsEl.replaceChildren();
      const related = record.related_records || [];

      if (related.length > 0) {
        related.forEach(r => {
          const card = document.createElement('div');
          card.className = 'relation-card';
          card.tabIndex = 0;
          card.setAttribute('role', 'button');
          card.setAttribute('aria-label', `Navigate to ${r.title}`);

          const relType = (r.relationship_type || 'RELATED_TOPIC').toUpperCase();
          const badgeClass = getRelationBadgeClass(relType);

          card.innerHTML = `
            <span class="relation-badge ${badgeClass}">${formatRelName(relType)}</span>
            <div class="relation-title">${escapeHtml(r.title || 'Related Standard')}</div>
            <div class="relation-meta">${escapeHtml(r.topic_name || r.knowledge_type || 'Standard')}</div>
          `;

          card.onclick = () => openDetailModal(r.knowledge_version_id);
          card.onkeydown = (e) => {
            if (e.key === 'Enter' || e.key === ' ') {
              e.preventDefault();
              openDetailModal(r.knowledge_version_id);
            }
          };

          chipsEl.appendChild(card);
        });
      } else {
        chipsEl.innerHTML = '<span class="muted" style="font-size: 12px; padding: 6px 0;">No additional related standards connected to this record.</span>';
      }

      // Provenance Card
      const provEl = $('modal-provenance');
      if (record.provenance && record.provenance.length > 0) {
        provEl.replaceChildren();
        record.provenance.forEach(p => {
          const row = document.createElement('div');
          row.style.marginBottom = '6px';
          let loc = [];
          if (p.sheet_name) loc.push(`Sheet: <strong>${escapeHtml(p.sheet_name)}</strong>`);
          if (p.range_reference) loc.push(`Range: <code>${escapeHtml(p.range_reference)}</code>`);
          if (p.line_start) loc.push(`Lines: <strong>${p.line_start}–${p.line_end || p.line_start}</strong>`);
          if (p.section_path) loc.push(`Section: <em>${escapeHtml(p.section_path)}</em>`);

          row.innerHTML = `
            <div><strong>${escapeHtml(p.source_file)}</strong> · <span class="muted">${escapeHtml(p.source_type || 'Source Document')}</span></div>
            ${loc.length > 0 ? `<div style="font-size: 11px; color: #475569; margin-top: 2px;">${loc.join(' · ')}</div>` : ''}
          `;
          provEl.appendChild(row);
        });
      } else {
        provEl.textContent = 'Grounded institutional standard (Global WFM Reference Standard).';
      }

      // Action Buttons
      $('modal-practice-btn').href = `/quiz?topic=${encodeURIComponent(record.primary_topic || record.topic || '')}`;
      $('modal-ask-btn').href = `/?q=${encodeURIComponent(`Explain ${displayTitle} and its operational application`)}`;

    } catch (err) {
      $('modal-content').textContent = `Failed to load record: ${err.message}`;
    }
  }

  function formatRelName(relType) {
    switch (relType) {
      case 'CALCULATION_OF': case 'FORMULA_FOR': return 'Formula & Calculation';
      case 'PREREQUISITE_FOR': return 'Prerequisite';
      case 'METRIC_OF': return 'Key Metric / KPI';
      case 'EXAMPLE_OF': return 'Worked Example';
      case 'RELATED_CONCEPT': return 'Connected Standard';
      default: return 'Related Topic';
    }
  }

  function getRelationBadgeClass(relType) {
    switch (relType) {
      case 'CALCULATION_OF': case 'FORMULA_FOR': return 'calculation';
      case 'PREREQUISITE_FOR': return 'prerequisite';
      case 'METRIC_OF': return 'metric';
      case 'EXAMPLE_OF': return 'example';
      default: return 'related';
    }
  }

  function closeModal() {
    $('knowledge-detail-modal').hidden = true;
  }

  // --- Main Data Fetcher & Controller ---

  async function loadRecords() {
    const params = {
      page: currentPage,
      page_size: pageSize,
    };
    if (currentDomain) params.domain = currentDomain;
    if (currentTopic) params.topic = currentTopic;
    if (currentType) params.knowledge_type = currentType;
    if (currentQuery) params.q = currentQuery;

    try {
      const data = await fetchKnowledge(params);
      if (!data) return;

      // Initialize or update taxonomy tree
      if (data.taxonomy && !taxonomyData) {
        taxonomyData = data.taxonomy;
        totalApprovedCount = data.taxonomy.total_approved || totalApprovedCount;
        $('stat-total-approved').innerHTML = `<strong>${totalApprovedCount.toLocaleString()}</strong> Verified Standards`;
        $('stat-domains-count').innerHTML = `<strong>${data.taxonomy.domains?.length || 11}</strong> Operational Domains`;
        renderDomainTiles(taxonomyData);
        updateTopicPillsForDomain();
      }

      renderRecords(data.items || data.records || [], data.total || 0, data.total_pages || 1);
    } catch (err) {
      console.error('Failed to load knowledge:', err);
      renderRecords([], 0, 1);
    }
  }

  // --- Helpers ---

  function formatSlugName(slug) {
    if (!slug) return 'General';
    return slug.split('-').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
  }

  function escapeHtml(str) {
    if (!str) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  // --- Initialization ---

  function init() {
    const searchInput = $('kb-search-input');
    const searchBtn = $('kb-search-btn');
    const searchClearBtn = $('kb-search-clear-btn');
    const resetBtn = $('kb-reset-btn');
    const clearFiltersLink = $('kb-clear-filters-link');
    const closeBtn = $('modal-close-btn');
    const doneBtn = $('modal-done-btn');
    const modalBackdrop = $('knowledge-detail-modal');

    // Parse URL query params
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get('domain')) currentDomain = urlParams.get('domain').toUpperCase();
    if (urlParams.get('topic')) currentTopic = urlParams.get('topic');
    if (urlParams.get('type') || urlParams.get('knowledge_type')) currentType = (urlParams.get('type') || urlParams.get('knowledge_type')).toUpperCase();
    if (urlParams.get('q')) {
      currentQuery = urlParams.get('q');
      searchInput.value = currentQuery;
      searchClearBtn.style.display = 'block';
    }

    const versionId = urlParams.get('id') || urlParams.get('version_id');

    // Search events
    searchInput.addEventListener('input', (e) => {
      currentQuery = e.target.value.trim();
      searchClearBtn.style.display = currentQuery ? 'block' : 'none';
      clearTimeout(debounceTimeout);
      debounceTimeout = setTimeout(() => {
        currentPage = 1;
        loadRecords();
      }, 300);
    });

    searchClearBtn.addEventListener('click', () => {
      searchInput.value = '';
      currentQuery = '';
      searchClearBtn.style.display = 'none';
      currentPage = 1;
      loadRecords();
    });

    searchBtn.addEventListener('click', () => {
      currentQuery = searchInput.value.trim();
      currentPage = 1;
      loadRecords();
    });

    // Reset filters
    const resetAll = () => {
      currentDomain = '';
      currentTopic = '';
      currentType = '';
      currentQuery = '';
      currentPage = 1;
      searchInput.value = '';
      searchClearBtn.style.display = 'none';
      updateDomainActiveUI();
      updateTopicPillsForDomain();
      $('type-pills-container')?.querySelectorAll('.facet-pill').forEach(p => {
        p.classList.toggle('active', (p.dataset.type || '') === '');
      });
      loadRecords();
    };

    resetBtn?.addEventListener('click', resetAll);
    clearFiltersLink?.addEventListener('click', resetAll);

    // Modal listeners
    closeBtn?.addEventListener('click', closeModal);
    doneBtn?.addEventListener('click', closeModal);
    modalBackdrop?.addEventListener('click', (e) => {
      if (e.target === modalBackdrop) closeModal();
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !modalBackdrop.hidden) closeModal();
    });

    // Setup static type pills
    setupTypePills();

    // Initial load
    loadRecords().then(() => {
      if (versionId) {
        openDetailModal(versionId);
      }
    });
  }

  document.addEventListener('DOMContentLoaded', init);
})();
