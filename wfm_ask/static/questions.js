(() => {
  const state = { question: null, version: null, isNew: true };
  const $ = (id) => document.getElementById(id);
  const fields = ["question-type", "difficulty", "topic", "subtopic", "question-text", "correct-answer", "distractors", "explanation", "tags", "source-version-id", "source-location-id", "created-by", "review-comment"];

  const text = (value) => String(value ?? "");
  const json = async (url, options = {}) => {
    const response = await fetch(url, { headers: { "Content-Type": "application/json" }, ...options });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = Array.isArray(body.errors) ? body.errors.join("; ") : body.message || body.error || "Request failed";
      throw new Error(detail);
    }
    return body;
  };
  const setMessage = (message, error = false) => {
    const element = $("editor-message");
    element.hidden = !message;
    element.textContent = message || "";
    element.classList.toggle("error", error);
  };
  const statusClass = (status) => text(status).toLowerCase().replace(/[^a-z_]/g, "");
  const make = (tag, className, value) => { const node = document.createElement(tag); if (className) node.className = className; if (value !== undefined) node.textContent = value; return node; };

  function formPayload() {
    return {
      question_type: $("question-type").value,
      difficulty: $("difficulty").value,
      topic: $("topic").value,
      subtopic: $("subtopic").value,
      question_text: $("question-text").value,
      correct_answer: $("correct-answer").value,
      distractors: $("distractors").value.split("\n").map((item) => item.trim()).filter(Boolean),
      explanation: $("explanation").value,
      tags: $("tags").value.split(",").map((item) => item.trim()).filter(Boolean),
      source_references: $("source-version-id").value.trim() && $("source-location-id").value.trim() ? [{ knowledge_version_id: $("source-version-id").value.trim(), source_location_id: $("source-location-id").value.trim() }] : [],
      created_by: $("created-by").value,
      review_comment: $("review-comment").value,
    };
  }

  function renderPreview() {
    const content = $("preview-content");
    content.replaceChildren();
    const payload = formPayload();
    content.append(make("p", "preview-question", payload.question_text || "Question text will appear here."));
    const answer = make("p", "preview-answer", `Correct answer: ${payload.correct_answer || "—"}`);
    content.append(answer);
    if (payload.distractors.length) content.append(make("p", "preview-answer", `Distractors: ${payload.distractors.join(" • ")}`));
    content.append(make("p", "preview-explanation", payload.explanation || "Explanation will appear here."));
    const source = payload.source_references.length ? `Source link: ${payload.source_references[0].knowledge_version_id} → ${payload.source_references[0].source_location_id}` : "No source link added yet.";
    content.append(make("p", "preview-source", source));
  }

  function fill(version) {
    state.version = version; state.isNew = false;
    $("editor-title").textContent = `Question ${version.question_id}`;
    $("editor-status").textContent = version.status;
    $("editor-status").className = `workflow-status ${statusClass(version.status)}`;
    $("preview-version").textContent = `Version ${version.version_number}`;
    $("question-type").value = version.question_type;
    $("difficulty").value = version.difficulty;
    $("topic").value = version.topic;
    $("subtopic").value = version.subtopic;
    $("question-text").value = version.question_text;
    $("correct-answer").value = typeof version.correct_answer === "boolean" ? String(version.correct_answer) : text(version.correct_answer);
    $("distractors").value = (version.distractors || []).join("\n");
    $("explanation").value = version.explanation;
    $("tags").value = (version.tags || []).join(", ");
    const source = (version.source_references || [])[0] || {};
    $("source-version-id").value = source.knowledge_version_id || "";
    $("source-location-id").value = source.source_location_id || "";
    $("created-by").value = version.created_by || "";
    $("review-comment").value = version.review_comment || "";
    renderPreview();
  }

  function resetForm() {
    state.question = null; state.version = null; state.isNew = true;
    $("question-form").reset();
    $("question-type").value = "MULTIPLE_CHOICE"; $("difficulty").value = "BEGINNER";
    $("editor-title").textContent = "New question"; $("editor-status").textContent = "DRAFT"; $("editor-status").className = "workflow-status"; $("preview-version").textContent = "";
    $("preview-content").replaceChildren(make("p", "muted", "Select a question or start writing to preview it."));
    setMessage("");
  }

  async function loadList() {
    const params = new URLSearchParams({
      q: $("filter-query").value,
      status: $("filter-status").value,
      question_type: $("filter-type").value,
      cognitive_level: $("filter-cognitive-level").value,
      difficulty: $("filter-difficulty").value,
      topic: $("filter-topic").value,
    });
    const data = await json(`/api/admin/questions?${params.toString()}`);
    const list = $("question-list"); list.replaceChildren(); $("list-empty").hidden = data.items.length !== 0;
    data.items.forEach((item) => {
      const button = make("button", `question-card ${state.version && state.version.question_version_id === item.question_version_id ? "selected" : ""}`);
      button.type = "button";
      const top = make("div", "question-card-top"); top.append(make("h3", "", item.question_text)); top.append(make("span", `status-label ${statusClass(item.status)}`, item.status));
      const meta = make("div", "question-card-meta");
      meta.append(make("span", "type-label", item.question_type.replaceAll("_", " ")));
      if (item.cognitive_level) meta.append(make("span", "type-label", item.cognitive_level));
      meta.append(make("span", "", `${item.topic} · ${item.difficulty}`));
      button.append(top, meta); button.addEventListener("click", () => selectQuestion(item.question_id)); list.append(button);
    });
  }

  async function selectQuestion(questionId) {
    try { const data = await json(`/api/admin/questions/${encodeURIComponent(questionId)}`); state.question = data; fill(data.versions[0]); await loadList(); setMessage(""); } catch (error) { setMessage(error.message, true); }
  }

  async function save(event) {
    event.preventDefault(); setMessage("Saving…");
    try {
      const payload = formPayload();
      const saved = state.isNew ? await json("/api/admin/questions", { method: "POST", body: JSON.stringify(payload) }) : await json(`/api/admin/questions/${encodeURIComponent(state.version.question_id)}/versions`, { method: "POST", body: JSON.stringify(payload) });
      state.question = await json(`/api/admin/questions/${encodeURIComponent(saved.question_id)}`); fill(saved); await loadList(); setMessage(`Saved version ${saved.version_number} as DRAFT.`);
    } catch (error) { setMessage(error.message, true); }
  }

  async function workflow(action) {
    if (!state.version) { setMessage("Select or save a question first.", true); return; }
    const actor = $("created-by").value.trim(); if (!actor) { setMessage("An actor is required for workflow actions.", true); return; }
    try {
      let response;
      const base = `/api/admin/questions/${encodeURIComponent(state.version.question_id)}/versions/${encodeURIComponent(state.version.question_version_id)}`;
      if (action === "submit") response = await json(`${base}/submit`, { method: "POST", body: JSON.stringify({ actor }) });
      if (action === "approve" || action === "reject") response = await json(`${base}/review`, { method: "POST", body: JSON.stringify({ actor, action: action === "approve" ? "APPROVE" : "REJECT", reason: $("review-comment").value }) });
      if (action === "archive") response = await json(`${base}/archive`, { method: "POST", body: JSON.stringify({ actor, reason: $("review-comment").value }) });
      fill(response); await loadList(); setMessage(`Question is now ${response.status}.`);
    } catch (error) { setMessage(error.message, true); }
  }

  async function findSources() {
    const query = $("source-version-id").value.trim() || $("topic").value.trim();
    try {
      const data = await json(`/api/admin/knowledge-sources?q=${encodeURIComponent(query)}`); const result = $("source-results"); result.replaceChildren(); result.hidden = data.items.length === 0;
      data.items.slice(0, 15).forEach((item) => { const button = make("button", "source-result"); button.type = "button"; button.append(make("strong", "", item.title || item.knowledge_version_id), make("span", "", `${item.knowledge_version_id} · ${item.source_location_id} · ${item.source_file || "source"}`)); button.addEventListener("click", () => { $("source-version-id").value = item.knowledge_version_id; $("source-location-id").value = item.source_location_id; renderPreview(); }); result.append(button); });
    } catch (error) { setMessage(error.message, true); }
  }

  async function generateQuestions() {
    const createdBy = $("created-by").value.trim();
    if (!createdBy) { setMessage("Enter Created by before generating draft questions.", true); $("created-by").focus(); return; }
    const button = $("generate-questions"); button.disabled = true; setMessage("Generating draft questions from approved knowledge…");
    try {
      const response = await json("/api/admin/questions/generate", {
        method: "POST",
        body: JSON.stringify({
          topic: $("generation-topic").value,
          difficulty: $("generation-difficulty").value,
          question_type: $("generation-type").value,
          number: Number($("generation-number").value),
          created_by: createdBy,
        }),
      });
      await loadList();
      setMessage(`Generated ${response.generated} DRAFT question${response.generated === 1 ? "" : "s"}. Human review is required before approval.`);
      if (response.questions && response.questions[0]) fill(response.questions[0]);
    } catch (error) { setMessage(error.message, true); }
    finally { button.disabled = false; }
  }

  async function openCoverageAnalytics() {
    const modal = $("coverage-modal");
    const container = $("coverage-modal-content");
    if (!modal || !container) return;
    modal.showModal();
    container.innerHTML = '<p class="muted">Loading question coverage analytics…</p>';
    try {
      const data = await json("/api/admin/questions/coverage");
      container.replaceChildren();

      // Metrics strip
      const strip = make("div", "metrics-strip");
      strip.style.marginBottom = "20px";

      const m1 = make("div", "metric-box");
      m1.append(make("div", "metric-label", "Total Questions"), make("div", "metric-value", String(data.total_questions)));

      const m2 = make("div", "metric-box");
      m2.append(make("div", "metric-label", "Approved"), make("div", "metric-value", String(data.total_approved)));

      const m3 = make("div", "metric-box");
      m3.append(make("div", "metric-label", "Drafts"), make("div", "metric-value", String(data.total_drafts)));

      const m4 = make("div", "metric-box");
      m4.append(make("div", "metric-label", "Topic Coverage"), make("div", "metric-value", `${data.coverage_percentage}%`));

      strip.append(m1, m2, m3, m4);
      container.appendChild(strip);

      // Cognitive Levels Breakdown
      const cogTitle = make("h3", "", "Cognitive Taxonomy Distribution");
      cogTitle.style.fontSize = "15px";
      cogTitle.style.marginBottom = "8px";
      container.appendChild(cogTitle);

      const cogGrid = make("div", "metrics-strip");
      cogGrid.style.marginBottom = "20px";
      const cogLevels = data.cognitive_distribution || {};
      ['RECALL', 'UNDERSTAND', 'APPLY', 'ANALYZE', 'DECIDE'].forEach((lvl) => {
        const item = cogLevels[lvl] || { total: 0, approved: 0 };
        const box = make("div", "metric-box");
        box.append(make("div", "metric-label", lvl), make("div", "metric-value", String(item.approved)), make("div", "field-hint", `${item.total} total`));
        cogGrid.appendChild(box);
      });
      container.appendChild(cogGrid);

      // Topic Coverage Table
      const topicTitle = make("h3", "", "Coverage by Approved Topic");
      topicTitle.style.fontSize = "15px";
      topicTitle.style.marginBottom = "8px";
      container.appendChild(topicTitle);

      const tableWrap = make("div", "history-table-wrap");
      tableWrap.style.maxHeight = "280px";
      tableWrap.style.overflowY = "auto";
      const table = make("table", "history-table");
      const thead = make("thead");
      thead.innerHTML = '<tr><th>Topic</th><th>Approved Questions</th><th>Total Questions</th><th>Status</th></tr>';
      table.appendChild(thead);

      const tbody = make("tbody");
      const topics = data.topics || [];
      topics.forEach((t) => {
        const tr = make("tr");
        const topicTd = make("td", "", t.topic);
        const appTd = make("td", "", String(t.approved_questions));
        const totTd = make("td", "", String(t.total_questions));
        const statTd = make("td");
        const isCovered = t.approved_questions > 0;
        const badge = make("span", `workflow-status ${isCovered ? "approved" : "rejected"}`, isCovered ? "COVERED" : "GAP");
        statTd.appendChild(badge);
        tr.append(topicTd, appTd, totTd, statTd);
        tbody.appendChild(tr);
      });
      table.appendChild(tbody);
      tableWrap.appendChild(table);
      container.appendChild(tableWrap);

      // Gaps callout
      if (data.uncovered_topics && data.uncovered_topics.length > 0) {
        const gapNotice = make("div", "editor-message error");
        gapNotice.style.marginTop = "16px";
        gapNotice.textContent = `Coverage Gaps: ${data.uncovered_topics.length} approved topic(s) have 0 approved questions: ${data.uncovered_topics.join(", ")}`;
        container.appendChild(gapNotice);
      }
    } catch (err) {
      container.innerHTML = `<p class="editor-message error">Failed to load coverage analytics: ${err.message}</p>`;
    }
  }

  fields.forEach((id) => $(id).addEventListener("input", renderPreview));
  $("question-form").addEventListener("submit", save); $("new-question").addEventListener("click", resetForm); $("find-sources").addEventListener("click", findSources);
  $("generate-questions").addEventListener("click", generateQuestions);
  $("submit-review").addEventListener("click", () => workflow("submit")); $("approve-question").addEventListener("click", () => workflow("approve")); $("reject-question").addEventListener("click", () => workflow("reject")); $("archive-question").addEventListener("click", () => workflow("archive"));

  const covBtn = $("coverage-btn");
  if (covBtn) covBtn.addEventListener("click", openCoverageAnalytics);
  const closeCovBtn = $("close-coverage-modal");
  if (closeCovBtn) closeCovBtn.addEventListener("click", () => $("coverage-modal")?.close());

  ["filter-query", "filter-status", "filter-type", "filter-cognitive-level", "filter-difficulty", "filter-topic"].forEach((id) => {
    const el = $(id);
    if (el) el.addEventListener("input", () => loadList().catch((error) => setMessage(error.message, true)));
  });
  resetForm(); loadList().catch((error) => setMessage(error.message, true));
})();
