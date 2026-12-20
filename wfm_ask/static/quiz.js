(() => {
  const state = { attemptId: null, accessToken: null, userId: null, questions: [] };
  const CANONICAL_TOPICS = ["capacity-planning", "financial-and-commercial-wfm", "forecasting", "governance-reporting-and-audit", "operational-data-and-tools", "real-time-management", "routing-and-multiskill", "scheduling-and-employee-convenience", "staffing-and-training", "vacation-and-timeoff", "wfm-foundations", "workload-and-contact-metrics"];
  const $ = (id) => document.getElementById(id);
  const make = (tag, className, value) => { const node = document.createElement(tag); if (className) node.className = className; if (value !== undefined) node.textContent = value; return node; };
  const text = (value) => String(value ?? "");
  const json = async (url, options = {}) => {
    const response = await fetch(url, { headers: { "Content-Type": "application/json" }, ...options });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error((body.errors || []).join("; ") || body.message || body.error || "Request failed");
    return body;
  };
  const message = (id, value, success = false) => { const node = $(id); node.hidden = !value; node.textContent = value || ""; node.classList.toggle("success", success); };

  function renderQuestions(questions) {
    const form = $("quiz-form"); form.replaceChildren();
    questions.forEach((question) => {
      const card = make("article", "quiz-question"); card.dataset.position = question.position;
      const heading = make("div", "quiz-question-heading"); heading.append(make("span", "quiz-question-number", `${question.position}.`), make("div", "quiz-question-text", question.question_text));
      card.append(heading, make("p", "quiz-question-meta", `${question.topic} · ${question.subtopic} · ${question.difficulty}`));
      if (question.options && question.options.length) {
        const options = make("div", "options-list"); question.options.forEach((option, index) => { const label = make("label", "option-label"); const input = document.createElement("input"); input.type = "radio"; input.name = `question-${question.position}`; input.value = option; input.id = `question-${question.position}-option-${index}`; label.append(input, make("span", "", option)); options.append(label); }); card.append(options);
      } else {
        const label = make("label", "", "Your answer"); const input = document.createElement("textarea"); input.name = `question-${question.position}`; input.maxLength = 10000; input.placeholder = "Enter your answer"; label.append(input); card.append(label);
      }
      form.append(card);
    });
  }

  function collectAnswers() {
    return state.questions.map((question) => {
      const card = document.querySelector(`.quiz-question[data-position="${question.position}"]`);
      const selected = card.querySelector("input[type=radio]:checked");
      const textarea = card.querySelector("textarea");
      return { position: question.position, answer: selected ? selected.value : (textarea ? textarea.value : "") };
    });
  }

  function renderResults(result) {
    $("quiz-panel").hidden = true; $("results-panel").hidden = false;
    const summary = $("score-summary"); summary.replaceChildren(); summary.append(
      make("div", "score-box", ""),
    );
    const scoreBox = summary.firstChild; scoreBox.replaceChildren(make("div", "score-value", `${text(result.score_percent)}%`), make("div", "score-label", `${result.correct_count} of ${result.total_questions} correct`));
    const topic = $("topic-results"); topic.replaceChildren(make("h3", "", "Performance by topic"));
    (result.topic_performance || []).forEach((item) => { const row = make("div", "result-topic-row"); row.append(make("span", "", item.topic), make("strong", "", `${item.score_percent}% (${item.correct}/${item.total})`)); topic.append(row); });
    const incorrect = $("incorrect-results"); incorrect.replaceChildren(make("h3", "", result.incorrect_questions.length ? "Review incorrect answers" : "Excellent work"));
    if (!result.incorrect_questions.length) incorrect.append(make("p", "muted", "You answered every question correctly."));
    (result.incorrect_questions || []).forEach((item) => {
      const card = make("article", "incorrect-card");
      const topicMeta = make("span", "eyebrow", item.topic || "WFM Topic");
      topicMeta.style.display = "block";
      topicMeta.style.marginBottom = "4px";

      const title = make("strong", "", `${item.position}. ${item.question_text}`);
      const yourAns = make("p", "", `Your answer: ${item.submitted_answer || "No answer"}`);
      const correctAns = make("p", "correct", `Correct answer: ${text(item.correct_answer)}`);
      const expl = make("p", "", `Explanation: ${item.explanation}`);

      const actionsRow = make("div", "response-actions-row");
      const askBtn = make("a", "action-btn calculator", "Ask WFM about this ↗");
      askBtn.href = `/?q=${encodeURIComponent(`Why is the correct answer "${item.correct_answer}" for: ${item.question_text}?`)}`;

      const kbBtn = make("a", "action-btn knowledge", "Review Knowledge Bank ↗");
      const srcVer = item.source_references && item.source_references[0] ? item.source_references[0].knowledge_version_id : "";
      kbBtn.href = srcVer ? `/knowledge?id=${encodeURIComponent(srcVer)}` : `/knowledge?topic=${encodeURIComponent(item.topic || "")}`;

      actionsRow.append(kbBtn, askBtn);
      card.append(topicMeta, title, yourAns, correctAns, expl, actionsRow);
      incorrect.append(card);
    });
    loadHistory().catch(() => {});
  }

  function renderTopicOptions(topics) {
    const datalist = $("topic-options");
    if (!datalist) return;
    datalist.replaceChildren();
    topics.forEach((topic) => { const option = document.createElement("option"); option.value = topic; datalist.append(option); });
  }

  async function loadTopics() {
    try {
      const body = await json("/api/quiz-topics");
      const topics = Array.isArray(body.topics) ? body.topics : (body.items || []);
      renderTopicOptions(topics.length ? topics : CANONICAL_TOPICS);
    } catch {
      renderTopicOptions(CANONICAL_TOPICS);
    }
  }

  async function start(event) {
    event.preventDefault(); message("start-message", "Starting quiz…", true);
    try {
      const attempt = await json("/api/quizzes", { method: "POST", body: JSON.stringify({ topic: $("quiz-topic").value, difficulty: $("quiz-difficulty").value, number: Number($("quiz-number").value) }) });
      state.attemptId = attempt.attempt_id; state.accessToken = attempt.access_token; state.userId = "me"; state.questions = attempt.questions;
      $("start-panel").hidden = true; $("results-panel").hidden = true; $("quiz-panel").hidden = false; $("quiz-title").textContent = attempt.topic || "WFM practice"; $("quiz-counter").textContent = `${attempt.total_questions} questions`; renderQuestions(attempt.questions); message("start-message", "");
    } catch (error) { message("start-message", error.message); }
  }

  async function submit() {
    const button = $("submit-quiz"); button.disabled = true; message("submit-message", "Scoring your answers securely…", true);
    try {
      const result = await json(`/api/quizzes/${encodeURIComponent(state.attemptId)}/submit`, { method: "POST", body: JSON.stringify({ user_id: state.userId, access_token: state.accessToken, answers: collectAnswers() }) });
      message("submit-message", "", false); renderResults(result);
    } catch (error) { message("submit-message", error.message); button.disabled = false; }
  }

  async function loadHistory() {
    const [performance, history] = await Promise.all([json(`/api/users/me/quiz-performance`), json(`/api/users/me/quiz-history?limit=10`)]);
    const performancePanel = $("performance"); performancePanel.replaceChildren();
    if (!performance.topics.length) performancePanel.append(make("p", "muted", "Complete a quiz to see topic performance."));
    performance.topics.forEach((item) => { const row = make("div", "performance-row"); const top = make("div", "performance-row-top"); top.append(make("span", "", item.topic), make("strong", "", `${item.accuracy_percent}%`)); row.append(top, make("div", "performance-row-meta", `${item.correct_answers}/${item.questions_answered} correct · ${item.attempts} attempt${item.attempts === 1 ? "" : "s"}`)); performancePanel.append(row); });
    const historyPanel = $("history"); historyPanel.replaceChildren();
    if (!history.attempts.length) historyPanel.append(make("p", "muted", "Your completed quizzes will appear here."));
    history.attempts.forEach((item) => { const row = make("div", "history-row"); const top = make("div", "history-row-top"); top.append(make("span", "", item.topic || "All topics"), make("strong", "", item.status === "SUBMITTED" ? `${item.score_percent}%` : item.status)); row.append(top, make("div", "history-row-meta", item.status === "SUBMITTED" ? `${item.correct_count}/${item.total_questions} correct · ${item.difficulty || "All difficulties"}` : "Not submitted")); historyPanel.append(row); });
  }

  $("start-form").addEventListener("submit", start); $("submit-quiz").addEventListener("click", submit); $("new-quiz").addEventListener("click", () => { $("results-panel").hidden = true; $("start-panel").hidden = false; }); $("refresh-history")?.addEventListener("click", () => loadHistory().catch((error) => message("start-message", error.message)));

  const urlParams = new URLSearchParams(window.location.search);
  const topicParam = urlParams.get('topic');
  if (topicParam && $("quiz-topic")) {
    $("quiz-topic").value = topicParam;
  }

  loadTopics().catch(() => renderTopicOptions(CANONICAL_TOPICS));
  loadHistory().catch(() => {});
})();
