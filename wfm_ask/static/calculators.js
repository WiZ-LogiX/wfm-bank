// Calculators Controller: Dynamic form rendering, domain tab filtering, and deterministic calculation execution

(function() {
  "use strict";

  const $ = (id) => document.getElementById(id);
  let allCalculators = [];
  let currentDomain = "";
  let activeCalculator = null;

  async function loadCalculators() {
    try {
      const res = await fetch('/api/calculators');
      if (!res.ok) throw new Error("Failed to load calculators list");
      const data = await res.json();
      allCalculators = data.items || [];

      // Check if a specific calculator was requested via query param ?calc=...
      const urlParams = new URLSearchParams(window.location.search);
      const requestedKey = urlParams.get('calc');

      renderList();

      if (requestedKey) {
        const found = allCalculators.find(c => c.key === requestedKey);
        if (found) {
          selectCalculator(found);
          return;
        }
      }

      // Default to the first calculator
      if (allCalculators.length > 0) {
        selectCalculator(allCalculators[0]);
      }
    } catch (err) {
      console.error("Calculators loading failed:", err);
    }
  }

  function renderList() {
    const container = $('calc-card-list');
    container.replaceChildren();

    const filtered = currentDomain
      ? allCalculators.filter(c => (c.domain || '').toUpperCase() === currentDomain)
      : allCalculators;

    if (filtered.length === 0) {
      container.innerHTML = '<p class="muted" style="padding: 12px;">No calculators found in this domain.</p>';
      return;
    }

    filtered.forEach(c => {
      const card = document.createElement('div');
      card.className = 'calc-select-card' + (activeCalculator?.key === c.key ? ' active' : '');
      card.dataset.key = c.key;
      card.tabIndex = 0;
      card.setAttribute('role', 'option');

      const title = document.createElement('h4');
      title.textContent = c.name;

      const desc = document.createElement('p');
      desc.textContent = c.description;

      card.append(title, desc);
      card.onclick = () => selectCalculator(c);
      card.onkeydown = (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          selectCalculator(c);
        }
      };

      container.appendChild(card);
    });
  }

  function selectCalculator(calc) {
    activeCalculator = calc;

    // Update active state in left list
    document.querySelectorAll('.calc-select-card').forEach(el => {
      if (el.dataset.key === calc.key) {
        el.classList.add('active');
        el.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      } else {
        el.classList.remove('active');
      }
    });

    // Populate Runner Header
    $('runner-domain').textContent = calc.domain;
    $('runner-title').textContent = calc.name;
    $('runner-desc').textContent = calc.description;
    $('runner-formula').textContent = calc.formula || 'Deterministic mathematical model';

    // Hide previous results
    $('results-wrapper').hidden = true;
    $('calc-status-msg').textContent = '';

    // Render Input Fields
    const grid = $('inputs-grid');
    grid.replaceChildren();

    (calc.inputs || []).forEach(inp => {
      const group = document.createElement('div');
      group.className = 'input-field-group';

      const label = document.createElement('label');
      label.htmlFor = `input-${inp.id}`;
      label.textContent = inp.label;

      const wrap = document.createElement('div');
      wrap.className = 'input-wrap';

      const input = document.createElement('input');
      input.type = 'number';
      input.id = `input-${inp.id}`;
      input.name = inp.id;
      input.value = inp.default !== undefined ? inp.default : '';
      if (inp.step) input.step = inp.step;
      if (inp.min !== undefined) input.min = inp.min;
      if (inp.max !== undefined) input.max = inp.max;
      input.required = true;

      const unit = document.createElement('span');
      unit.className = 'input-unit';
      unit.textContent = inp.unit || '';

      wrap.append(input, unit);
      group.append(label, wrap);
      grid.appendChild(group);
    });
  }

  async function handleCalculate(e) {
    e.preventDefault();
    if (!activeCalculator) return;

    const btn = $('btn-run-calc');
    btn.disabled = true;
    $('calc-status-msg').textContent = 'Computing deterministic result…';

    const payload = {};
    (activeCalculator.inputs || []).forEach(inp => {
      const val = $(`input-${inp.id}`).value.trim();
      payload[inp.id] = Number(val);
    });

    try {
      const res = await window.fetchWithCsrf(`/api/calculators/${encodeURIComponent(activeCalculator.key)}/calculate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.message || data.error || 'Calculation failed');
      }

      displayResult(data);
      $('calc-status-msg').textContent = '✓ Verified calculation complete';
      $('calc-status-msg').style.color = '#15803d';
    } catch (err) {
      $('calc-status-msg').textContent = `⚠️ Error: ${err.message}`;
      $('calc-status-msg').style.color = '#dc2626';
      $('results-wrapper').hidden = true;
    } finally {
      btn.disabled = false;
    }
  }

  function displayResult(res) {
    $('results-wrapper').hidden = false;

    // Value & Unit
    const formatted = typeof res.result === 'number' ? Number(res.result.toFixed(4)).toString() : res.result;
    $('res-val').textContent = formatted;
    $('res-unit').textContent = res.result_unit || '';

    // Steps
    const stepsList = $('res-steps-list');
    stepsList.replaceChildren();
    if (res.calculation_steps && res.calculation_steps.length > 0) {
      res.calculation_steps.forEach(s => {
        const li = document.createElement('li');
        li.textContent = s;
        stepsList.appendChild(li);
      });
      $('res-trace-section').hidden = false;
    } else {
      $('res-trace-section').hidden = true;
    }

    // Assumptions
    const assumptionsList = $('res-assumptions-list');
    assumptionsList.replaceChildren();
    if (res.assumptions && res.assumptions.length > 0) {
      res.assumptions.forEach(a => {
        const li = document.createElement('li');
        li.textContent = a;
        assumptionsList.appendChild(li);
      });
      $('res-assumptions-box').hidden = false;
    } else {
      $('res-assumptions-box').hidden = true;
    }

    // Citations
    const citationsList = $('res-citations-list');
    citationsList.replaceChildren();
    if (res.source_references && res.source_references.length > 0) {
      res.source_references.forEach(cit => {
        const div = document.createElement('div');
        div.style.marginBottom = '4px';
        div.innerHTML = `📘 <strong>${cit}</strong>`;
        citationsList.appendChild(div);
      });
    } else {
      citationsList.textContent = 'Global WFM Standards Procedure v24.0.0';
    }

    $('results-wrapper').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  function init() {
    // Domain tabs listener
    document.querySelectorAll('.domain-tab').forEach(tab => {
      tab.addEventListener('click', () => {
        document.querySelectorAll('.domain-tab').forEach(t => t.classList.remove('active'));
        tab.classList.add('active');
        currentDomain = (tab.dataset.domain || '').toUpperCase();
        renderList();
      });
    });

    $('calc-form').addEventListener('submit', handleCalculate);
    loadCalculators();
  }

  document.addEventListener('DOMContentLoaded', init);
})();
