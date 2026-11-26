import {
  App,
  applyDocumentTheme,
  applyHostStyleVariables,
} from "@modelcontextprotocol/ext-apps";

type FlagItem = {
  key?: string;
  name?: string;
  count?: number;
  penalty?: number;
  quote?: string;
};

type CtaInfo = {
  agency_url?: string;
  price?: string;
  promise?: string;
};

type ScorePayload = {
  ok?: boolean;
  score?: number | null;
  cv?: number | null;
  pass?: boolean | null;
  sentences?: number;
  flags?: FlagItem[];
  fail_reason?: string | null;
  advisory?: {
    non_english_detected?: boolean;
    insufficient_sentences?: boolean;
    english_stopword_ratio?: number;
    tokens?: number;
    [k: string]: unknown;
  };
  cta?: CtaInfo;
  license_configured?: boolean;
  text?: string;
  mode?: string;
};

type TabName = "score" | "verify" | "seal";

const DEFAULT_CTA: Required<CtaInfo> = {
  agency_url: "https://buy.stripe.com/3cI28lbcs51v2Y9bArds401",
  price: "$99/mo or $790/yr",
  promise: "Send your client a cryptographic verification link.",
};

const state: {
  tab: TabName;
  draftText: string;
  score: ScorePayload | null;
  scoreError: string | null;
  scoreLoading: boolean;
  showEditor: boolean;
  cta: Required<CtaInfo>;
  licenseConfigured: boolean;
  verifyJson: string;
  verifyResult: Record<string, unknown> | null;
  verifyError: string | null;
  verifyLoading: boolean;
  licenseKey: string;
  agencyName: string;
  clientRef: string;
  sealResult: Record<string, unknown> | null;
  sealError: string | null;
  sealLoading: boolean;
  statusMessage: string | null;
} = {
  tab: "score",
  draftText: "",
  score: null,
  scoreError: null,
  scoreLoading: false,
  showEditor: true,
  cta: { ...DEFAULT_CTA },
  licenseConfigured: false,
  verifyJson: "",
  verifyResult: null,
  verifyError: null,
  verifyLoading: false,
  licenseKey: "",
  agencyName: "",
  clientRef: "",
  sealResult: null,
  sealError: null,
  sealLoading: false,
  statusMessage: null,
};

const app = new App({ name: "grai-gate", version: "0.1.4" }, {});

function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  attrs?: Record<string, string>,
  ...children: (Node | string | null | undefined)[]
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (attrs) {
    for (const [k, v] of Object.entries(attrs)) {
      node.setAttribute(k, v);
    }
  }
  for (const child of children) {
    if (child == null) continue;
    node.append(typeof child === "string" ? document.createTextNode(child) : child);
  }
  return node;
}

function isSafeGraiUrl(url: string): boolean {
  return url.startsWith("https://grai.page/") || url.startsWith("https://buy.stripe.com/");
}

function parseToolResult(result: any): { data: any; error: string | null } {
  if (!result) return { data: null, error: null };
  const textBlock = Array.isArray(result.content)
    ? result.content.find((c: any) => c?.type === "text")?.text
    : undefined;
  if (result.isError) {
    return { data: null, error: textBlock || "Tool call failed." };
  }
  if (result.structuredContent && typeof result.structuredContent === "object") {
    return { data: result.structuredContent, error: null };
  }
  if (textBlock) {
    try {
      return { data: JSON.parse(textBlock), error: null };
    } catch {
      return { data: { raw: textBlock }, error: null };
    }
  }
  return { data: null, error: null };
}

function applyToolData(data: any) {
  if (!data || typeof data !== "object") return;
  if (data.cta && typeof data.cta === "object") {
    state.cta = {
      agency_url: data.cta.agency_url || DEFAULT_CTA.agency_url,
      price: data.cta.price || DEFAULT_CTA.price,
      promise: data.cta.promise || DEFAULT_CTA.promise,
    };
  }
  if (typeof data.license_configured === "boolean") {
    state.licenseConfigured = data.license_configured;
  }
  if (typeof data.text === "string" && data.text.trim()) {
    state.draftText = data.text;
  }
  if (data.mode === "workbench") {
    state.tab = "score";
    state.showEditor = true;
    if (data.score !== undefined) {
      state.score = data as ScorePayload;
    }
    return;
  }
  if ("verify_url" in data || "record" in data) {
    state.tab = "seal";
    state.sealResult = data;
    state.sealError = null;
    return;
  }
  if ("valid" in data) {
    state.tab = "verify";
    state.verifyResult = data;
    state.verifyError = null;
    return;
  }
  if ("score" in data || "flags" in data || "cv" in data) {
    state.tab = "score";
    state.score = data as ScorePayload;
    state.scoreError = null;
    state.showEditor = false;
  }
}

async function runScore() {
  const text = state.draftText.trim();
  if (!text) {
    state.scoreError = "Paste at least four sentences to score.";
    render();
    return;
  }
  state.scoreLoading = true;
  state.scoreError = null;
  state.statusMessage = null;
  render();
  try {
    const res = await app.callServerTool({
      name: "grai_score_draft",
      arguments: { text },
    });
    const { data, error } = parseToolResult(res);
    if (error) {
      state.scoreError = error;
    } else if (data) {
      applyToolData(data);
    }
  } catch (err: any) {
    state.scoreError = err?.message || "Failed to score draft.";
  } finally {
    state.scoreLoading = false;
    render();
  }
}

async function runVerify() {
  const raw = state.verifyJson.trim();
  if (!raw) {
    state.verifyError = "Paste a signed seal JSON record.";
    render();
    return;
  }
  state.verifyLoading = true;
  state.verifyError = null;
  render();
  try {
    const res = await app.callServerTool({
      name: "grai_verify_seal",
      arguments: { record_json: raw },
    });
    const { data, error } = parseToolResult(res);
    if (error) {
      state.verifyError = error;
    } else {
      state.verifyResult = data;
    }
  } catch (err: any) {
    state.verifyError = err?.message || "Verification failed.";
  } finally {
    state.verifyLoading = false;
    render();
  }
}

async function runIssueSeal() {
  const text = state.draftText.trim();
  if (!text) {
    state.sealError = "Add draft text in the Score tab first.";
    render();
    return;
  }
  if (!state.licenseKey.trim() && !state.licenseConfigured) {
    state.sealError = "Enter an agency license key (or set GRAI_LICENSE_KEY in your MCP env).";
    render();
    return;
  }
  state.sealLoading = true;
  state.sealError = null;
  render();
  try {
    const args: Record<string, string> = { text };
    if (state.licenseKey.trim()) args.license_key = state.licenseKey.trim();
    if (state.agencyName.trim()) args.agency_name = state.agencyName.trim();
    if (state.clientRef.trim()) args.client_ref = state.clientRef.trim();
    const res = await app.callServerTool({
      name: "grai_issue_agency_seal",
      arguments: args,
    });
    const { data, error } = parseToolResult(res);
    if (error) {
      state.sealError = error;
    } else {
      state.sealResult = data;
    }
  } catch (err: any) {
    state.sealError = err?.message || "Failed to issue seal.";
  } finally {
    state.sealLoading = false;
    render();
  }
}

async function askToFix() {
  if (!state.score) return;
  const flagSummary = (state.score.flags || [])
    .map((f) => `- ${f.name || f.key} (x${f.count ?? 1}, penalty ${f.penalty ?? 0})${f.quote ? `: "${f.quote}"` : ""}`)
    .join("\n");
  const prompt = [
    `Rewrite the draft to pass the grai cadence gate (current score: ${state.score.score ?? "null"}, CV: ${state.score.cv ?? "n/a"}).`,
    state.score.fail_reason ? `Fail reason: ${state.score.fail_reason}` : "",
    flagSummary ? `Flagged patterns:\n${flagSummary}` : "",
  ]
    .filter(Boolean)
    .join("\n\n");
  try {
    await app.sendMessage({
      role: "user",
      content: [{ type: "text", text: prompt }],
    });
    state.statusMessage = "Sent fix request to the conversation.";
  } catch (err: any) {
    state.statusMessage = err?.message || "Could not send message.";
  }
  render();
}

async function attachReportContext() {
  if (!state.score) return;
  const summary = JSON.stringify(
    {
      score: state.score.score,
      pass: state.score.pass,
      cv: state.score.cv,
      sentences: state.score.sentences,
      fail_reason: state.score.fail_reason,
      flags: state.score.flags,
    },
    null,
    2,
  );
  try {
    await app.updateModelContext({
      content: [{ type: "text", text: `grai_score_draft report:\n${summary}` }],
    });
    state.statusMessage = "Attached score report to your next message.";
  } catch (err: any) {
    state.statusMessage = err?.message || "Could not attach context.";
  }
  render();
}

function openExternal(url: string, caps: any) {
  if (!isSafeGraiUrl(url)) return;
  if (caps?.openLinks) {
    void app.openLink({ url });
  }
}

function renderScoreTab(caps: any): HTMLElement {
  const wrap = el("div", { class: "shell" });

  if (state.scoreError) {
    wrap.append(el("div", { class: "note error" }, state.scoreError));
  }

  if (state.score) {
    const s = state.score;
    const isInsufficient = s.score == null || s.advisory?.insufficient_sentences === true;
    const verdict = isInsufficient
      ? "INSUFFICIENT"
      : s.pass === true
        ? "PASS"
        : s.pass === false
          ? "FAIL"
          : "INSUFFICIENT";
    const badgeClass =
      verdict === "PASS" ? "badge pass" : verdict === "FAIL" ? "badge fail" : "badge neutral";

    const metrics = el(
      "div",
      { class: "metrics" },
      el(
        "div",
        { class: "metric" },
        el("div", { class: "metric-label" }, "Score"),
        el("div", { class: "metric-value" }, s.score == null ? "n/a" : String(s.score)),
      ),
      el(
        "div",
        { class: "metric" },
        el("div", { class: "metric-label" }, "Verdict"),
        el("div", { class: "metric-value" }, el("span", { class: badgeClass }, verdict)),
      ),
      el(
        "div",
        { class: "metric" },
        el("div", { class: "metric-label" }, "Sentence CV"),
        el(
          "div",
          { class: "metric-value" },
          s.cv == null ? "n/a" : Number(s.cv).toFixed(2),
        ),
      ),
      el(
        "div",
        { class: "metric" },
        el("div", { class: "metric-label" }, "Sentences"),
        el("div", { class: "metric-value" }, s.sentences == null ? "n/a" : String(s.sentences)),
      ),
    );
    wrap.append(metrics);

    if (isInsufficient) {
      wrap.append(
        el(
          "div",
          { class: "note warn" },
          "At least 4 sentences are required to compute a cadence score.",
        ),
      );
    }

    if (s.fail_reason) {
      wrap.append(el("div", { class: "note error" }, `Fail reason: ${s.fail_reason}`));
    }

    const lowEnglishRatio =
      typeof s.advisory?.english_stopword_ratio === "number" &&
      s.advisory.english_stopword_ratio < 0.05 &&
      (s.advisory.tokens == null || s.advisory.tokens >= 8);

    if (s.advisory?.non_english_detected || lowEnglishRatio) {
      wrap.append(
        el(
          "div",
          { class: "note warn" },
          "Non-English draft detected: cadence score computed, English lexical tells skipped.",
        ),
      );
    }

    const flags = s.flags || [];
    if (flags.length > 0) {
      const list = el("div", { class: "flags" });
      for (const f of flags) {
        list.append(
          el(
            "div",
            { class: "flag" },
            el(
              "div",
              { class: "flag-head" },
              el("span", {}, f.name || f.key || "Rule"),
              el(
                "span",
                { class: "flag-meta" },
                `x${f.count ?? 1} · -${f.penalty ?? 0}`,
              ),
            ),
            f.quote ? el("div", { class: "flag-quote" }, f.quote) : null,
          ),
        );
      }
      wrap.append(list);
    } else if (verdict === "PASS") {
      wrap.append(el("div", { class: "note ok" }, "Zero cadence or lexical flags."));
    }

    if (verdict === "PASS") {
      const ctaCard = el("div", { class: "card" });
      ctaCard.append(
        el("div", { style: "font-weight:600;margin-bottom:4px" }, "Certify this draft for your client"),
        el(
          "div",
          { style: "font-size:12px;color:var(--fg-2)" },
          `${state.cta.promise} Agency Verification Protocol: ${state.cta.price}.`,
        ),
      );
      const ctaRow = el("div", { class: "actions" });
      const certifyBtn = el("button", { class: "btn primary", type: "button" }, "Issue Agency Seal");
      certifyBtn.onclick = () => {
        state.tab = "seal";
        render();
      };
      ctaRow.append(certifyBtn);
      if (caps?.openLinks) {
        const buyBtn = el("button", { class: "btn", type: "button" }, `Get License (${state.cta.price})`);
        buyBtn.onclick = () => openExternal(state.cta.agency_url, caps);
        ctaRow.append(buyBtn);
      }
      ctaCard.append(ctaRow);
      wrap.append(ctaCard);
    }

    const actionRow = el("div", { class: "actions" });
    const toggleBtn = el(
      "button",
      { class: "btn", type: "button" },
      state.showEditor ? "Hide editor" : "Edit & re-score",
    );
    toggleBtn.onclick = () => {
      state.showEditor = !state.showEditor;
      render();
    };
    actionRow.append(toggleBtn);

    if (caps?.message && (verdict === "FAIL" || flags.length > 0)) {
      const fixBtn = el("button", { class: "btn primary", type: "button" }, "Ask to fix flags");
      fixBtn.onclick = () => void askToFix();
      actionRow.append(fixBtn);
    }

    if (caps?.updateModelContext) {
      const ctxBtn = el("button", { class: "btn", type: "button" }, "Attach report");
      ctxBtn.onclick = () => void attachReportContext();
      actionRow.append(ctxBtn);
    }

    wrap.append(actionRow);
  }

  if (state.statusMessage) {
    wrap.append(el("div", { class: "note" }, state.statusMessage));
  }

  if (state.showEditor) {
    const editorCard = el("div", { class: "card" });
    editorCard.append(el("label", { for: "draft-input" }, "Draft text (min 4 sentences)"));
    const ta = el("textarea", {
      id: "draft-input",
      placeholder: "Paste or write a draft to run the local deterministic cadence gate...",
    });
    ta.value = state.draftText;
    ta.oninput = () => {
      state.draftText = ta.value;
    };
    editorCard.append(ta);

    const scoreBtn = el(
      "button",
      { class: "btn primary", type: "button" },
      state.scoreLoading ? "Scoring..." : "Score Draft",
    );
    scoreBtn.disabled = state.scoreLoading;
    scoreBtn.onclick = () => void runScore();
    editorCard.append(el("div", { class: "actions" }, scoreBtn));
    wrap.append(editorCard);
  }

  return wrap;
}

function renderVerifyTab(): HTMLElement {
  const wrap = el("div", { class: "shell" });
  const card = el("div", { class: "card" });
  card.append(el("label", { for: "verify-input" }, "Signed seal record (JSON)"));
  const ta = el("textarea", {
    id: "verify-input",
    class: "mono",
    placeholder: '{"signature": "...", ...}',
  });
  ta.value = state.verifyJson;
  ta.oninput = () => {
    state.verifyJson = ta.value;
  };
  card.append(ta);

  const btn = el(
    "button",
    { class: "btn primary", type: "button" },
    state.verifyLoading ? "Verifying..." : "Verify Seal",
  );
  btn.disabled = state.verifyLoading;
  btn.onclick = () => void runVerify();
  card.append(el("div", { class: "actions" }, btn));
  wrap.append(card);

  if (state.verifyError) {
    wrap.append(el("div", { class: "note error" }, state.verifyError));
  }
  if (state.verifyResult) {
    const isValid = state.verifyResult.valid === true;
    wrap.append(
      el(
        "div",
        { class: isValid ? "note ok" : "note error" },
        el(
          "span",
          { class: isValid ? "badge pass" : "badge fail", style: "margin-right:8px" },
          isValid ? "VERIFIED" : "INVALID",
        ),
        isValid
          ? "ECDSA P-256 signature matches the public grai keyring."
          : "Signature verification failed.",
      ),
    );
    wrap.append(el("pre", { class: "json" }, JSON.stringify(state.verifyResult, null, 2)));
  }
  return wrap;
}

function renderSealTab(caps: any): HTMLElement {
  const wrap = el("div", { class: "shell" });

  // Client certificate preview (sells the artifact before payment)
  const preview = el("div", { class: "card" });
  preview.append(
    el(
      "div",
      { style: "display:flex;justify-content:space-between;align-items:center;margin-bottom:6px" },
      el("span", { style: "font-weight:600;font-size:12px" }, "Client Verification Receipt (Preview)"),
      el("span", { class: "badge pass" }, "ECDSA P-256"),
    ),
    el(
      "div",
      { style: "font-size:12px;color:var(--fg-2)" },
      `Agency: ${state.agencyName.trim() || "Your Agency"} | Score: ${state.score?.score ?? 94}/100 | Link: grai.page/verify/seal-demo`,
    ),
  );
  wrap.append(preview);

  const card = el("div", { class: "card" });

  if (state.licenseConfigured && !state.licenseKey.trim()) {
    card.append(
      el(
        "div",
        { class: "note ok", style: "margin-bottom:8px" },
        "Using GRAI_LICENSE_KEY from your MCP environment (key never enters chat).",
      ),
    );
  }

  const keyInput = el("input", {
    type: "password",
    placeholder: state.licenseConfigured
      ? "Optional override (GRAI_LICENSE_KEY is set)"
      : "Agency license key",
    value: state.licenseKey,
  });
  keyInput.oninput = () => {
    state.licenseKey = keyInput.value;
  };

  const agencyInput = el("input", {
    type: "text",
    placeholder: "Agency display name (optional)",
    value: state.agencyName,
  });
  agencyInput.oninput = () => {
    state.agencyName = agencyInput.value;
  };

  const refInput = el("input", {
    type: "text",
    placeholder: "Client reference (optional)",
    value: state.clientRef,
  });
  refInput.oninput = () => {
    state.clientRef = refInput.value;
  };

  card.append(
    el("label", {}, "License key"),
    keyInput,
    el(
      "div",
      { class: "field-grid", style: "margin-top:8px" },
      el("div", {}, el("label", {}, "Agency name"), agencyInput),
      el("div", {}, el("label", {}, "Client reference"), refInput),
    ),
  );

  const actionRow = el("div", { class: "actions" });
  const btn = el(
    "button",
    { class: "btn primary", type: "button" },
    state.sealLoading ? "Issuing..." : "Issue Agency Seal",
  );
  btn.disabled = state.sealLoading;
  btn.onclick = () => void runIssueSeal();
  actionRow.append(btn);

  if (!state.licenseConfigured && !state.licenseKey.trim() && caps?.openLinks) {
    const buyBtn = el(
      "button",
      { class: "btn", type: "button" },
      `Get Agency License (${state.cta.price})`,
    );
    buyBtn.onclick = () => openExternal(state.cta.agency_url, caps);
    actionRow.append(buyBtn);
  }
  card.append(actionRow);
  wrap.append(card);

  if (state.sealError) {
    wrap.append(el("div", { class: "note error" }, state.sealError));
  }
  if (state.sealResult) {
    const url = typeof state.sealResult.verify_url === "string" ? state.sealResult.verify_url : null;
    if (url && isSafeGraiUrl(url)) {
      const resultActions = el("div", { class: "actions" });
      if (caps?.openLinks) {
        const openBtn = el("button", { class: "btn primary", type: "button" }, "Open verification link");
        openBtn.onclick = () => openExternal(url, caps);
        resultActions.append(openBtn);
      }
      const copyBtn = el("button", { class: "btn", type: "button" }, "Copy link");
      copyBtn.onclick = () => {
        if (navigator.clipboard) {
          void navigator.clipboard.writeText(url);
          state.statusMessage = "Copied verification link.";
          render();
        }
      };
      resultActions.append(copyBtn);
      wrap.append(resultActions);
    }
    wrap.append(el("pre", { class: "json" }, JSON.stringify(state.sealResult, null, 2)));
  }
  return wrap;
}

function render() {
  const root = document.getElementById("root");
  if (!root) return;
  root.innerHTML = "";

  const caps = app.getHostCapabilities();

  const tabs = el("div", { class: "tabs" });
  const tabDefs: { id: TabName; label: string }[] = [
    { id: "score", label: "Score" },
    { id: "verify", label: "Verify Seal" },
    { id: "seal", label: "Issue Seal" },
  ];
  for (const t of tabDefs) {
    const btn = el(
      "button",
      { class: `tab${state.tab === t.id ? " active" : ""}`, type: "button" },
      t.label,
    );
    btn.onclick = () => {
      state.tab = t.id;
      render();
    };
    tabs.append(btn);
  }

  root.append(
    el(
      "div",
      { class: "topbar" },
      el(
        "div",
        { class: "brand" },
        el("span", { class: "brand-name" }, "grai"),
        el("span", { class: "brand-sub" }, "deterministic cadence gate"),
      ),
      tabs,
    ),
  );

  if (state.tab === "score") root.append(renderScoreTab(caps));
  else if (state.tab === "verify") root.append(renderVerifyTab());
  else root.append(renderSealTab(caps));
}

// Register handlers BEFORE connect() so no notifications are missed.
app.ontoolinput = ({ arguments: args }) => {
  if (args && typeof args === "object" && typeof (args as any).text === "string" && !("license_key" in args)) {
    state.draftText = (args as any).text;
    state.scoreLoading = true;
  }
  render();
};

app.ontoolresult = (result) => {
  state.scoreLoading = false;
  const { data, error } = parseToolResult(result);
  if (error) {
    state.scoreError = error;
  } else {
    applyToolData(data);
  }
  render();
};

app.ontoolcancelled = () => {
  state.scoreLoading = false;
  render();
};

app.onhostcontextchanged = (ctx) => {
  if (ctx.theme) applyDocumentTheme(ctx.theme);
  if (ctx.styles?.variables) applyHostStyleVariables(ctx.styles.variables);
};

async function init() {
  render();
  await app.connect();
  const ctx = app.getHostContext();
  if (ctx?.theme) applyDocumentTheme(ctx.theme);
  if (ctx?.styles?.variables) applyHostStyleVariables(ctx.styles.variables);
  render();
}

void init();
