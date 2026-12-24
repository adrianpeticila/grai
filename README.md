<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.webp" />
  <img src="assets/hero-light.webp" alt="grai: The gatekeeper and proof engine for human voice. 9 structural rules, CV >= 0.32 burstiness floor, ECDSA P-256 verification seals, and grai-mcp v0.1.6." width="100%" />
</picture>

<br /><br />

<p align="center">
  <a href="https://grai.page"><img src="https://img.shields.io/badge/Live%20Workbench-grai.page-C82820?style=for-the-badge" alt="grai.page" /></a>
  <a href="https://grai.page/ai-tells/"><img src="https://img.shields.io/badge/Free%20Checker-AI%20Tells-141413?style=for-the-badge" alt="AI Tell Checker" /></a>
  <a href="https://grai.page/try"><img src="https://img.shields.io/badge/OpenAI%20Plugin-grai--mcp%20v0.1.6-C82820?style=for-the-badge" alt="OpenAI Plugin" /></a>
  <a href="https://grai.page/methodology"><img src="https://img.shields.io/badge/Study-134%2C522%20Posts-141413?style=for-the-badge" alt="Empirical Study" /></a>
  <a href="https://grai.page/proof"><img src="https://img.shields.io/badge/Proof%20Registry-3%20Live%20Records-141413?style=for-the-badge" alt="Proof Registry" /></a>
  <a href="https://grai.page/how-it-works"><img src="https://img.shields.io/badge/Gate-9%20Rules%20%2B%20CV%200.32-141413?style=for-the-badge" alt="Gate Mechanics" /></a>
  <a href="https://grai.page/faq/"><img src="https://img.shields.io/badge/Buyer%20FAQ-12%20Questions-141413?style=for-the-badge" alt="Buyer FAQ" /></a>
  <a href="https://grai.page/vs/"><img src="https://img.shields.io/badge/Comparisons-36%20Pages-141413?style=for-the-badge" alt="Comparisons" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Open%20Core-MIT-141413?style=for-the-badge" alt="MIT License" /></a>
</p>

<p align="center">
  <a href="https://grai.page/#test"><img src="https://img.shields.io/badge/Score%20Your%20Draft%20%C2%B7%20Free-C82820?style=for-the-badge" alt="Score Your Draft · Free" /></a>
  <a href="https://grai.page/pricing/"><img src="https://img.shields.io/badge/Commercial%20Workbench%20%C2%B7%20v3.3.0-141413?style=for-the-badge" alt="Commercial Workbench · v3.3.0" /></a>
</p>

</div>

---

## Proof: Empirical Baseline & Live Verification Systems

**Empirical Research & Live Protocol:** Calibrated on **134,522 organic LinkedIn posts** across **1,499 verified founder profiles** (Q1 2023 to Q3 2026, LigoSocial Research CC BY 4.0; CV row computed by grai). Live public registry at [grai.page/proof](https://grai.page/proof) hosts **3 live records** (including one intentionally rejected AI template at `34/100`, `CV 0.14`, unsigned `not_issued_failed_gate`) with zero prose stored.

| Sentence Burstiness (`CV = sigma / mu`) | Arrow & Emoji Cascades | Mocked Cliché Vocabulary |
| :--- | :--- | :--- |
| **0.48 → 0.23 (-52.1%)**<br />Sentence rhythm collapsed between Q1 2023 and Q3 2026. ([Methodology](https://grai.page/methodology)) | **0.6% → 12.3% (+20.5x)**<br />Structural templates multiplied while buzzwords fell. ([Methodology](https://grai.page/methodology)) | **4.2% → 0.5% (-88.1%)**<br />Writers deleted mocked words but kept model rhythm. ([Methodology](https://grai.page/methodology)) |

**The Gate Contract:** Input raw text. Get a binary PASS or FAIL against **9 structural rules** (8 core regex rules plus paragraph bridge detection) + **`CV = sigma / mu >= 0.32` burstiness floor** + **Unicode integrity** (12 deterministic checks in local Python `grai-mcp`: 8 hard rules + 4 scored advisory rules). Output clean text plus an ECDSA P-256 signed audit card (`grai.page/seal#<record>` or `grai.page/verify/:hash`).

> **Scope:** Calibrated on non-fiction English prose. Dialogue-heavy fiction inflates sentence-length variation, so a pass on fiction is not evidence of anything. Non-English drafts receive the cadence CV score plus a non-blocking advisory note. This is a deterministic style gate, not a probabilistic authorship detector ([grai vs. AI detectors](https://grai.page/vs/ai-detectors)).

---

## Ways to Run grai

| Track | What You Get | Price | Start Here |
| :--- | :--- | :---: | :--- |
| **01. Free Browser Scorer & AI Tell Checker** | Same 9-rule web cadence gate and `CV >= 0.32` floor running locally in your browser. Zero account, zero upload, stateless `/api/score` endpoint. | **$0** | [grai.page/#test →](https://grai.page/#test)<br />[grai.page/ai-tells/ →](https://grai.page/ai-tells/) |
| **02. Open-Core Skill & `grai-mcp v0.1.6`** | MIT-licensed 5-file instruction harness, Agent Skill (`skill/grai/`), zero-dependency Python stdio MCP server (`uvx --from grai-mcp grai-gate-mcp`, 12 checks), Remote Streamable HTTP (`https://grai.page/api/mcp`, 6 tools), and OpenAI ChatGPT Plugin. | **$0 (MIT)** | [OpenAI Plugin →](https://grai.page/try)<br />[MCP Guide →](MCP.md) |
| **03. Solo-Boutique Annual Lock** | Commercial `v3.3.0` local-first HTML5 workbench (`643 KB` single file), 1 to 3 executive voice profiles, Voice DNA profiler, 3-galley Writing Desk, Style Lock, and instant self-serve Stripe delivery. | **$490/yr** | [Lock Solo-Boutique →](https://buy.stripe.com/fZueV74O451vgOZ47Zds406)<br />[Pricing →](https://grai.page/pricing/) |
| **04. Agency Annual Lock** | Commercial licence for client work, up to 10 executive client profiles, printable A4 Client Voice DNA Dossiers, server-signed ECDSA P-256 seals (`grai.page/verify/:hash`), and offline `.grai` team sync. | **$790/yr** | [Lock Agency Annual →](https://buy.stripe.com/dRmfZb2FWalP42d5c3ds402)<br />[Proof Registry →](https://grai.page/proof) |
| **05. Q1 Founding Fleet** | Enterprise fleet deployment, custom multi-executive calibration, signed audit infrastructure, December 2026 invoice, January 5, 2027 kickoff. | **$3,500/quarter** | [Reserve Q1 Fleet →](https://buy.stripe.com/9B6bIVcgw0Lf42dgULds407)<br />[Enterprise →](https://grai.page/enterprise) |

---

## Technical Architecture, MCP Setup & Deep Dives

<details>
<summary><strong>Empirical Study Table &amp; Gate Mechanics (134,522 Posts, 9 Web Rules / 12 CLI Checks + CV Floor)</strong></summary>

<br />

### The Blocklist Paradox (Q1 2023 to Q3 2026)

Source: LigoSocial Research, "Do AI-Written LinkedIn Posts Get Less Engagement?" (`https://ligosocial.com/research/ai-linkedin-posts`, CC BY 4.0, Finding 7). The CV row is grai's own computation on the same 134,522-post corpus. Full paper at [grai.page/methodology](https://grai.page/methodology) ([Markdown mirror](https://grai.page/methodology.md)).

| Linguistic Signal | Q1 2023 | Q3 2026 | Observed Delta |
| :--- | :---: | :---: | :---: |
| Opening Formula (`"Here is why"` / `"The truth is"`) | `1.3%` | `9.6%` | **+7.4x** |
| Forced Opposition (`"Not X, but Y"`) | `1.2%` | `5.9%` | **+4.9x** |
| Arrow & Emoji Bullet Cascades (`->`, `↳`, `🚀`) | `0.6%` | `12.3%` | **+20.5x** |
| Mocked Cliché Vocabulary | `4.2%` | `0.5%` | **-88.1%** |
| Mean Sentence Burstiness (`CV = sigma / mu`) | `0.48` | `0.23` | **-52.1%** |

### Architecture: Harness Over Fine-Tuning

<p align="center">
  <img src="assets/grai-architecture.svg" width="100%" alt="grai deterministic signal chain and cockpit score comparison" />
</p>

1. **Voice DNA Extraction (`03 VOICE DNA PROFILER`):** Ingests 5 to 20 real posts and computes median sentence length, burstiness coefficient (`CV = sigma / mu`), sentence starters, punctuation density, and forbidden angles.
2. **Premise Sparring (`02 THE WRITING DESK`):** Challenges safe or unanchored ideas (`Counter-Punch`, `Adopt Angle`, or `Bypass`) and drafts three structural galleys: **THE SCALPEL**, **THE BROADSHEET**, and **THE LEDGER**.
3. **Deterministic Cadence Gate (`01 CADENCE GATE`):** Runs outside the LLM in the browser and Cloudflare Worker against **9 structural rules** (8 `GRAI_RULES` regex checks: `CONTRASTIVE_NEGATION`, `LESS_MORE_SYMMETRY`, `EPIPHANY_OPENER`, `ARROW_BULLET_SLOP`, `TRIADIC_PADDING`, `LEXICAL_SLOP`, `VERDICT_COLON`, `PROSE_TRIAD`, plus paragraph-level `SMOOTH_BRIDGE`), enforces `CV = sigma / mu >= 0.32` (`FLAT_BURSTINESS`), and checks Unicode integrity (zero-width chars, mixed-script homoglyphs, BiDi/tag spoofing). The local Python engine (`gate.py`) runs **12 checks** (8 hard rules + 4 scored advisory rules) + `CV >= 0.32` floor.

Full rule penalties, CV bands, and offline seal mechanics: [grai.page/how-it-works](https://grai.page/how-it-works).

</details>

<details>
<summary><strong>MCP Server (`grai-mcp v0.1.6`), Free Scoring API &amp; Embeddable Widget</strong></summary>

<br />

### MCP Server (Claude Desktop, Cursor, Cline, Windsurf, ChatGPT)

Published on PyPI as **`grai-mcp v0.1.6`** (`io.github.adrianpeticila/grai-mcp` in the Official MCP Registry, Python `>=3.9`, zero third-party dependencies).

- **OpenAI ChatGPT Plugin (live):** [grai.page/try](https://grai.page/try)
- **Remote Streamable HTTP Endpoint (6 tools):** `https://grai.page/api/mcp` (`grai_score_draft`, `grai_open_workbench`, `grai_issue_agency_seal`, `grai_verify_seal`, `grai_repair_draft`, `grai_usage`)
- **Local stdio Server (4 tools):** `grai_score_draft` and `grai_open_workbench` run 100% offline with zero API keys.

```json
{
  "mcpServers": {
    "grai-gate": {
      "command": "uvx",
      "args": ["--from", "grai-mcp", "grai-gate-mcp"]
    }
  }
}
```

### Free Scoring API

`GET https://grai.page/api/score?text=...` or `POST https://grai.page/api/score` with `{"text": "..."}` returns the score, CV against the `0.32` floor, and flagged rules. Stateless, no API key, no prose stored.

### Embeddable Audit Widget

```html
<iframe src="https://grai.page/embed?ref=PARTNER_ID" width="100%" height="520" frameborder="0"></iframe>
```

</details>

<details>
<summary><strong>Repository Structure, Dual-Licence Model &amp; Workbench Security</strong></summary>

<br />

This public repository ships the **open-core MIT layer** (`instructions/`, `skill/grai/`, and `packages/grai-mcp/`). The standalone commercial HTML5 workbench (`v3.3.0`, `643 KB`), hosted verification seals (`grai.page/verify/:hash`), and commercial plans are governed by [COMMERCIAL-LICENCE.md](COMMERCIAL-LICENCE.md).

```text
grai/
├── assets/                   # Editorial banners, brand mark (grai-logo.svg), architecture diagram
├── instructions/             # MIT Licensed: LLM-agnostic 5-file instruction harness
│   ├── SYSTEM-PROMPT.md      # Core operating contract and mode definitions
│   ├── voice.md              # Quantitative Voice DNA extraction spec & 2023-2026 empirical table
│   ├── write.md              # Premise sparring and 3-galley drafting rules
│   ├── platforms.md          # Sourced platform character limits and fold cuts
│   └── visuals.md            # Typography card and visual prompt specifications
├── packages/grai-mcp/        # MIT Licensed: PyPI package grai-mcp v0.1.6 (stdlib-only)
├── skill/grai/               # MIT Licensed: Ready-to-mount Agent Skill
├── research/methodology.md   # Empirical audit of 134,522 LinkedIn posts
├── llms.txt & llms-full.txt  # AI agent grounding specifications
├── COMMERCIAL-LICENCE.md     # Commercial workbench & seal licence terms
└── LICENSE                   # MIT License (scoped to open-core layer)
```

- **Pre-Built Workbench CSP:** Ships with `default-src 'none'; connect-src 'none'` for zero-network Copy-Paste ("Any AI") mode (`< 1,800 char` dense prompt builder).
- **Custom Source Build:** Edit `connect-src` in `source/src/app.html` and rebuild with `python3 scripts/build.py` for direct BYOK API calls or local Ollama (`http://localhost:11434`).
- **Arcade Mastery & Ghost Sweep (v3.2.0+):** Six mechanical habit locks, 1-click Ghost Sweep for invisible Unicode artifacts (`\u200B-\u200D`, `\uFEFF`, soft hyphens), and printable Season 0 A4 SHA-256 recap.

</details>

<details>
<summary><strong>Name &amp; Mark Origin, 36 Comparisons &amp; Canonical References</strong></summary>

<br />

- **Why `grai`:** Always written in lowercase. Archaic Romanian word for the physical grain and living timbre of a human voice. The mark fuses a lowercase press-type **`g`** with **`sigma`** (standard deviation), anchoring `CV = sigma / mu`.
- **36 Benchmarks & Comparisons:** Full index at [grai.page/vs/](https://grai.page/vs/), including [grai vs. AI detectors](https://grai.page/vs/ai-detectors), [grai vs. Voice Skills](https://grai.page/vs/voice-skills), and [grai vs. Prosode](https://grai.page/vs/prosode).
- **Third-Party Directory:** [grai.page on SaaSHub](https://www.saashub.com/grai-page-alternatives)
- **Agent Grounding:** [llms.txt](https://grai.page/llms.txt) · [llms-full.txt](https://grai.page/llms-full.txt) · [Buyer FAQ (12 questions)](https://grai.page/faq/)
- **Author & Canonical Identity:** Adrian M. Peticila · Wikidata [`Q140362129`](https://www.wikidata.org/wiki/Q140362129) · ORCID [`0009-0005-9601-9527`](https://orcid.org/0009-0005-9601-9527)
- **Sponsor Open-Core Maintenance:** [GitHub Sponsors](https://github.com/sponsors/adrianpeticila) (`$25/mo` name and link + priority triage; `$100/mo` logo + prioritized bug reports and feature requests).

</details>

---

<div align="center">

### Your cadence. Measured. Then drafted.

<p align="center">
  <a href="https://grai.page/#test"><img src="https://img.shields.io/badge/Score%20Your%20Draft%20%C2%B7%20Free-C82820?style=for-the-badge" alt="Score Your Draft · Free" /></a>
  <a href="https://grai.page/try"><img src="https://img.shields.io/badge/Try%20in%20ChatGPT%20%C2%B7%20Free-141413?style=for-the-badge" alt="Try in ChatGPT · Free" /></a>
  <a href="https://grai.page/pricing/"><img src="https://img.shields.io/badge/Lock%20Annual%20Workbench-141413?style=for-the-badge" alt="Lock Annual Workbench" /></a>
</p>

</div>
