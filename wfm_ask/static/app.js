(function () {
  "use strict";

  const form = document.getElementById("ask-form");
  const questionInput = document.getElementById("question");
  const sendButton = document.getElementById("send-button");
  const messages = document.getElementById("messages");
  const newConversation = document.getElementById("new-conversation");
  let conversationId = null;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function addUserMessage(text) {
    const article = element("article", "message user-message");
    const avatar = element("div", "avatar user-avatar", "You");
    const body = element("div", "message-body");
    body.appendChild(element("p", "message-label", "You"));
    body.appendChild(element("p", "user-question", text));
    article.append(avatar, body);
    messages.appendChild(article);
    article.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function addLoadingMessage() {
    const article = element("article", "message assistant-message loading-message");
    article.id = "loading-message";
    article.appendChild(element("div", "avatar assistant-avatar", "W"));
    const body = element("div", "message-body");
    body.appendChild(element("p", "message-label", "Ask WFM"));
    const dots = element("div", "loading-dots");
    dots.append(element("span"), element("span"), element("span"));
    body.appendChild(dots);
    article.appendChild(body);
    messages.appendChild(article);
    article.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function appendCitation(parent, citation) {
    const card = element("div", "citation-card");
    if (citation.knowledge_version_id) {
      card.style.cursor = "pointer";
      card.title = "View source record in Knowledge Bank";
      card.onclick = () => {
        window.location.href = `/knowledge?id=${encodeURIComponent(citation.knowledge_version_id)}`;
      };
    }
    card.appendChild(element("span", "citation-icon", "↗"));
    const content = element("div", "citation-content");
    content.appendChild(element("strong", "citation-source", citation.source_file || "Approved source"));
    content.appendChild(element("span", "citation-location", citation.display || "Source location available"));
    card.appendChild(content);
    parent.appendChild(card);
  }

  function appendCalculation(parent, calculation) {
    if (!calculation) return;
    const section = element("section", "calculation-card");
    const headerRow = element("div", "calculation-eyebrow-row");
    headerRow.appendChild(element("p", "eyebrow", "Deterministic Calculation"));
    headerRow.appendChild(element("span", "verified-tag", "✓ Verified Math"));
    section.appendChild(headerRow);
    if (calculation.formula) section.appendChild(element("code", "formula-line", calculation.formula));
    if (calculation.result !== null && calculation.result !== undefined) {
      const result = element("p", "calculation-result", `${calculation.result} ${calculation.result_unit || ""}`.trim());
      section.appendChild(result);
    }
    if (calculation.missing_inputs && calculation.missing_inputs.length) {
      section.appendChild(element("p", "calculation-note", `Needed: ${calculation.missing_inputs.join(", ")}`));
    }
    if (calculation.errors && calculation.errors.length) {
      section.appendChild(element("p", "calculation-error", calculation.errors.join(" ")));
    }
    if (calculation.steps && calculation.steps.length) {
      const list = element("ol", "steps-list");
      calculation.steps.forEach((step) => list.appendChild(element("li", "", step)));
      section.appendChild(list);
    }
    parent.appendChild(section);
  }

  function appendAssistantResponse(response) {
    const article = element("article", "message assistant-message");
    article.appendChild(element("div", "avatar assistant-avatar", "W"));
    const body = element("div", "message-body");
    const labelRow = element("div", "answer-label-row");
    labelRow.appendChild(element("p", "message-label", "Ask WFM"));

    // Mode Badge
    const mode = response.mode || "EXTRACTIVE";
    let modeClass = "mode-badge";
    let modeText = "Mode: Extractive";
    if (mode === "GROUNDED_LLM") {
      modeClass = "mode-badge llm";
      modeText = "Mode: Grounded LLM";
    } else if (mode === "DETERMINISTIC_CALCULATION") {
      modeClass = "mode-badge calc";
      modeText = "Mode: Deterministic Math";
    }
    labelRow.appendChild(element("span", modeClass, modeText));

    const status = response.grounded ? "Grounded answer" : "Evidence check";
    labelRow.appendChild(element("span", response.grounded ? "answer-status grounded" : "answer-status", status));

    if (response.grounded && response.confidence !== undefined) {
      const confPct = Math.round(Number(response.confidence) * 100);
      labelRow.appendChild(element("span", "confidence-badge", `${confPct}% Confidence`));
    }

    body.appendChild(labelRow);
    body.appendChild(element("p", response.grounded ? "answer-text" : "answer-text refusal", response.answer || "I couldn't find enough approved WFM knowledge to answer this reliably."));

    // Key Points
    if (response.key_points && response.key_points.length) {
      const kpCard = element("div", "key-points-card");
      kpCard.appendChild(element("div", "key-points-title", "Key Points"));
      const list = element("ul", "key-points-list");
      response.key_points.forEach((point) => list.appendChild(element("li", "", point)));
      kpCard.appendChild(list);
      body.appendChild(kpCard);
    }

    if (response.explanation) body.appendChild(element("p", "explanation-text", response.explanation));
    appendCalculation(body, response.calculation);

    // Response Action Buttons: Seamless cross-subsystem navigation
    const actionsRow = element("div", "response-actions-row");

    // Determine primary topic
    let topic = null;
    if (response.related_topics && response.related_topics.length) {
      topic = response.related_topics[0];
    } else if (response.related_knowledge && response.related_knowledge.length && response.related_knowledge[0].primary_topic) {
      topic = response.related_knowledge[0].primary_topic;
    }

    if (topic) {
      const practiceBtn = element("a", "action-btn practice");
      practiceBtn.href = `/quiz?topic=${encodeURIComponent(topic)}`;
      practiceBtn.innerHTML = `<span>✏️</span> Practice: ${topic}`;
      actionsRow.appendChild(practiceBtn);
    } else if (response.grounded) {
      const practiceBtn = element("a", "action-btn practice");
      practiceBtn.href = `/quiz`;
      practiceBtn.innerHTML = `<span>✏️</span> Practice in Quiz Engine`;
      actionsRow.appendChild(practiceBtn);
    }

    // Determine knowledge link
    const firstRel = (response.related_knowledge && response.related_knowledge.length) ? response.related_knowledge[0] : null;
    if (firstRel && firstRel.knowledge_version_id) {
      const kbBtn = element("a", "action-btn knowledge");
      kbBtn.href = `/knowledge?id=${encodeURIComponent(firstRel.knowledge_version_id)}`;
      kbBtn.innerHTML = `<span>📖</span> Open Source Record`;
      actionsRow.appendChild(kbBtn);
    } else if (topic) {
      const kbBtn = element("a", "action-btn knowledge");
      kbBtn.href = `/knowledge?topic=${encodeURIComponent(topic)}`;
      kbBtn.innerHTML = `<span>📖</span> Browse ${topic} in Bank`;
      actionsRow.appendChild(kbBtn);
    } else {
      const kbBtn = element("a", "action-btn knowledge");
      kbBtn.href = `/knowledge`;
      kbBtn.innerHTML = `<span>📖</span> Browse Knowledge Bank`;
      actionsRow.appendChild(kbBtn);
    }

    // Determine calculator link
    let calcKey = null;
    if (response.calculation && (response.calculation.key || response.calculation.module)) {
      calcKey = response.calculation.key || response.calculation.module;
    }
    if (calcKey) {
      const calcBtn = element("a", "action-btn calculator");
      calcBtn.href = `/calculators?calc=${encodeURIComponent(calcKey)}`;
      calcBtn.innerHTML = `<span>🧮</span> Run in Calculator`;
      actionsRow.appendChild(calcBtn);
    } else if (response.formula || (topic && /erlang|staff|shrink|occup|sla|workload/i.test(topic))) {
      const calcBtn = element("a", "action-btn calculator");
      calcBtn.href = `/calculators`;
      calcBtn.innerHTML = `<span>🧮</span> Interactive Calculators`;
      actionsRow.appendChild(calcBtn);
    }

    if (actionsRow.children.length > 0) {
      body.appendChild(actionsRow);
    }

    if (response.citations && response.citations.length) {
      const section = element("section", "response-section");
      section.appendChild(element("h4", "section-title", "Sources"));
      response.citations.forEach((citation) => appendCitation(section, citation));
      body.appendChild(section);
    }
    if (response.related_knowledge && response.related_knowledge.length) {
      const section = element("section", "response-section");
      section.appendChild(element("h4", "section-title", "Related knowledge"));
      response.related_knowledge.forEach((item) => {
        const related = element("div", "related-card");
        if (item.knowledge_version_id) {
          related.style.cursor = "pointer";
          related.title = "View record in Knowledge Bank";
          related.onclick = () => {
            window.location.href = `/knowledge?id=${encodeURIComponent(item.knowledge_version_id)}`;
          };
        }
        related.appendChild(element("strong", "", item.title || "Knowledge item"));
        related.appendChild(element("span", "related-meta", `${item.knowledge_type || "Knowledge"} · ${item.primary_topic || "WFM"}`));
        if (item.excerpt) related.appendChild(element("p", "related-excerpt", item.excerpt));
        section.appendChild(related);
      });
      body.appendChild(section);
    }
    if (response.related_questions && response.related_questions.length) {
      const section = element("section", "response-section");
      section.appendChild(element("h4", "section-title", "Related questions"));
      const list = element("div", "related-question-list");
      response.related_questions.forEach((question) => {
        const button = element("button", "related-question", question);
        button.type = "button";
        button.addEventListener("click", () => {
          questionInput.value = question;
          questionInput.focus();
        });
        list.appendChild(button);
      });
      section.appendChild(list);
      body.appendChild(section);
    }
    article.appendChild(body);
    messages.appendChild(article);
    article.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  async function askQuestion(event) {
    event.preventDefault();
    const question = questionInput.value.trim();
    if (!question || sendButton.disabled) return;
    addUserMessage(question);
    questionInput.value = "";
    sendButton.disabled = true;
    sendButton.querySelector("span").textContent = "Checking…";
    addLoadingMessage();
    try {
      const response = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, conversation_id: conversationId })
      });
      const payload = await response.json();
      const loading = document.getElementById("loading-message");
      if (loading) loading.remove();
      if (!response.ok) throw new Error(payload.message || "The request could not be completed.");
      conversationId = payload.conversation_id || conversationId;
      appendAssistantResponse(payload);
    } catch (error) {
      const loading = document.getElementById("loading-message");
      if (loading) loading.remove();
      appendAssistantResponse({ answer: error.message || "The request could not be completed.", status: "ERROR", grounded: false });
    } finally {
      sendButton.disabled = false;
      sendButton.querySelector("span").textContent = "Ask question";
      questionInput.focus();
    }
  }

  document.querySelectorAll(".suggestion").forEach((button) => {
    button.addEventListener("click", () => {
      questionInput.value = button.textContent;
      questionInput.focus();
    });
  });
  newConversation.addEventListener("click", () => {
    conversationId = null;
    messages.querySelectorAll(".message:not(.welcome-message)").forEach((node) => node.remove());
    questionInput.focus();
  });
  form.addEventListener("submit", askQuestion);
})();
