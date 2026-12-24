# grai vs. Componi: $490/yr Local Voice Gate vs. €12/mo Cloud LinkedIn Autopilot (2026)

> **Last verified against public pricing and vendor documentation:** 2026-11-16
> **Next scheduled audit:** 2026-12-16
> **Canonical URL:** https://grai.page/vs/componi

**Direct Answer:** Componi is an EU cloud platform for LinkedIn content. It starts with a 90-day free beta, then Pro Standard at €12/month, Pro Ambassador at €9.99/month for life with a referral, and Founding Member at €4.99/month for life for the first 200 users. It bundles seven modules, unlimited LinkedIn accounts and 10 native languages. `grai` ($490/yr Solo, or $790/yr Agency) is an approximately 643 KB local HTML5 workbench. It measures your own posts, audits every draft against 8 deterministic structural rules plus a `CV >= 0.32` burstiness floor, and keeps up to 10 client profiles with SHA-256 content-hashed A4 Dossiers signed with ECDSA P-256 and anchored in Cloudflare KV (`grai.page/verify/:hash`).

### TL;DR Comparison

| Option | Best For | Starting Price | Key Difference |
| :--- | :--- | :--- | :--- |
| **`grai`** (Solo) | One founder or writer who wants a local Voice DNA profile and a deterministic cadence gate before publishing. | **$490/yr** | about 643 KB local HTML5 file. 9 structural rules + `CV >= 0.32` floor + exact span highlights + targeted repair. |
| **`grai`** (Agency) | Ghostwriters and boutique studios checking up to 10 client voices with a printable proof artifact. | **$790/yr** | Up to 10 isolated client profiles + SHA-256 content-hashed A4 Client Voice DNA Dossiers signed with ECDSA P-256 and anchored in Cloudflare KV (`grai.page/verify/:hash`) + public ECDSA P-256 verification links. |
| **Componi** (Pro Standard) | Solos who want a cloud workflow from idea to LinkedIn post, with autopilot and analytics. | **€12/mo** after a 90-day free beta | Seven modules, unlimited LinkedIn accounts, 10 native languages, 6-level Autopilot and Engagement Inbox. |
| **Componi** (Founding Member) | Price-sensitive buyers who want the lowest lifetime price and can act before the first 200 spots fill. | **€4.99/mo lifetime** | Same Standard modules, limited to the first 200 users, with a lifetime price guarantee. |

---

## 1. Two Different Jobs: Publishing Autopilot vs. Voice Gate

Componi starts with the publishing loop. You build a Voice Profile, generate posts in the Post Engine, plan a week in Content Studio, schedule through Autopilot, answer comments in the Engagement Inbox, and read the result in Analytics. The promise is output: more posts, less manual work, one dashboard.

`grai` starts with measurement. You paste 5 to 20 posts you actually wrote. It extracts a quantitative Voice DNA profile: average sentence length, sentence-length variance, openings, endings, signature words. Every later draft is checked against 9 structural rules plus a burstiness floor at `CV >= 0.32`, and the exact failing span is highlighted in the text. The check runs in one file, in the browser. No account. No server.

The purchase decision is not "which tool writes more". It is "do you want a cloud autopilot that publishes for you, or a local gate that decides whether the draft sounds like you". Componi sells the first. `grai` sells the second.

---

## 2. Where Componi Wins vs. Where grai Wins

### Where Componi Wins

- **Price of entry:** the 90-day free beta costs nothing and needs no card. Pro Standard is €12/month, Ambassador is €9.99/month for life, and Founding is €4.99/month for life for the first 200 users. `grai` has no free tier.
- **Publishing workflow:** Post Engine, Content Studio, Weekly Plan, 6-level Autopilot and Engagement Inbox cover the work from idea to published post and comments. `grai` stops at the draft.
- **Unlimited LinkedIn accounts:** the Standard plan lists unlimited LinkedIn accounts. `grai` never connects to LinkedIn at all.
- **Native languages:** Componi lists 10 native languages for the product and the content workflow. `grai` extracts a voice profile in any language, but its 8 deterministic structural rules are tuned for English.
- **EU positioning:** GDPR compliance, EU data residency and SOC 2 in progress are stated on the pricing page. Useful for buyers who want a European vendor.

### Where grai Wins

- **Deterministic gate:** 8 regex rules plus a `CV >= 0.32` floor, with exact span highlights and targeted repair. The same input returns the same result. Componi's Voice Profile is a generation feature, not a mechanical rhythm check.
- **Local ownership:** the shipped `grai.html` runs with `connect-src 'none'`. Profiles and drafts live in browser `localStorage` and portable `.grai` files, not in a vendor workspace.
- **No LinkedIn OAuth:** `grai` never holds a session token and never schedules or publishes. There is no automation surface to restrict.
- **Client proof ($790/yr Agency):** up to 10 isolated client profiles, SHA-256 content-hashed A4 Client Voice DNA Dossiers signed with ECDSA P-256 and anchored in Cloudflare KV (`grai.page/verify/:hash`). Componi's pricing page does not list a per-client proof artifact.
- **One annual price for 10 client voices:** $790/yr Agency against a per-account cloud subscription. The Agency price does not grow with every client profile.

---

## 3. Side-by-Side Technical and Commercial Matrix

| Criterion | grai (Solo $490/yr / Agency $790/yr) | Componi (Free beta / Pro €12/mo / Ambassador €9.99 / Founding €4.99) |
| :--- | :--- | :--- |
| Pricing model | **$490/yr** (Solo) or **$790/yr** (Agency) | Free for 90 days, then **€12/mo** Standard, **€9.99/mo** Ambassador, or **€4.99/mo lifetime** Founding for the first 200 |
| Billing unit | One licence, up to 10 client profiles on Agency | One cloud account with unlimited LinkedIn accounts on Standard |
| Primary job | Measure and enforce your own or a client's cadence before publishing | Generate, plan, publish and measure LinkedIn content from one cloud workspace |
| Cadence verification | Deterministic 8 regex rules + `CV >= 0.32` floor + exact span highlights + targeted repair | Voice Profile used for generation, without a published deterministic sentence-rhythm gate |
| Where profiles live | Browser `localStorage` and portable `.grai` files on disk | Hosted inside the Componi cloud account |
| LinkedIn connection | None. `grai` never schedules or publishes | LinkedIn accounts connected for autopilot and publishing |
| Publishing and analytics | None. It writes and audits text only | 6-level Autopilot, Engagement Inbox and Analytics included |
| Languages | Voice extraction in any language. The 8 deterministic rules are tuned for English | 10 native languages listed for the product and content workflow |
| Client proof | SHA-256 content-hashed A4 Client Voice DNA Dossier signed with ECDSA P-256 and anchored in Cloudflare KV (`grai.page/verify/:hash`) | No per-client deterministic cadence record or public verification link stated |
| What happens if you stop paying | You keep `grai.html` and your `.grai` voice files permanently | Access to the cloud workspace and its profiles stops |

---

## 4. 12-Month and 24-Month Total Cost Comparison

Componi prices are in EUR and grai prices are in USD. No exchange-rate conversion is applied, because the two vendors bill in different currencies. The Founding price is limited to the first 200 users and should be treated as a launch price, not the standard price.

| Setup | Month 1 | 12-Month Total | 24-Month Total | What Is Included |
| :--- | :--- | :--- | :--- | :--- |
| **Componi Free Beta** | €0 | €0 for 90 days, then the chosen plan | Depends on the plan chosen after the beta | Full access for 90 days, one LinkedIn account |
| **Componi Pro Standard** | €12 | €144 | €288 | All seven modules, unlimited LinkedIn accounts, 10 languages |
| **Componi Pro Ambassador** | €9.99 | €119.88 | €239.76 | Same as Standard with a permanent 20% referral discount |
| **Componi Founding Member** | €4.99 | €59.88 | €119.76 | Same as Standard, lifetime price, first 200 users only |
| **`grai` Solo Offline Edition** (annual) | $490 | $490 | $980 | One voice profile + 9-rule Cadence Gate + `grai-mcp` |
| **`grai` Agency Verification Protocol** (annual) | $790 | $790 | $1,580 | Up to 10 client profiles + SHA-256 content-hashed A4 Dossiers signed with ECDSA P-256 and anchored in Cloudflare KV (`grai.page/verify/:hash`) |
| **`grai` Agency Verification Protocol** (monthly) | $99 | $1,188 | $2,376 | Same Agency features, cancellable monthly |

---

## 5. Privacy and Data Flow Boundary

- **Shipped Pre-Built Kit (`grai.html`):** Ships with a Content Security Policy (`default-src 'none'; style-src 'unsafe-inline'; font-src data:; img-src data:; script-src 'unsafe-inline'; connect-src 'none'; object-src 'none'; base-uri 'none'`) that allows inline styles and inline scripts (plus `data:` fonts and images) while blocking direct API connections (`connect-src 'none'`) from the page. Out of the box, it runs in Copy-Paste mode.
- **Browser Storage:** Voice profiles, samples and drafts are stored in your browser's `localStorage` when available. If your browser blocks `localStorage` on local `file://` pages, `grai` falls back to in-memory session storage, which lasts until the tab closes. Export a `.grai` backup file to keep the profile permanently on disk.
- **When data leaves your machine:** only when you paste a prompt into Claude, ChatGPT or Gemini in Copy-Paste mode, when you run a custom source build with BYOK and send a prompt to your chosen provider, or when you export and share a `.grai` file or PDF Dossier yourself. Componi keeps the profile, drafts, schedule and analytics inside its cloud workspace by design.
- **Language scope:** voice extraction works in any language you paste. The 8 deterministic structural rules are tuned for English. Test a non-English draft before you rely on the rule count.

---

## 6. Verdict: Which Should You Choose?

**Choose Componi (€12/mo, or €4.99/mo Founding while it lasts) if:** the job is publishing volume and you want a cloud workflow from idea to post. The 90-day beta removes the trial risk, and the Autopilot plus Engagement Inbox save real hours if LinkedIn is your main channel.

**Choose grai ($490/yr Solo, or $790/yr Agency) if:** the job is voice fidelity and proof. You want a deterministic 9-rule + `CV >= 0.32` gate, exact span repairs, portable `.grai` profiles, and up to 10 client Dossiers with public ECDSA verification for one flat annual price.

**Use both if:** Componi handles planning and publishing, and `grai` runs the final cadence check before anything is queued. The two do not overlap.

**Do not buy grai if:** you want a free 90-day beta, a €4.99 lifetime price, automatic LinkedIn posting, an engagement inbox, analytics, unlimited LinkedIn accounts, or deterministic structural checks in a language other than English. Componi is the better buy for those jobs.

---

## Frequently Asked Questions

### How does Componi pricing compare with grai?

Componi offers a 90-day free beta with no card, then Pro Standard at €12 per month, Pro Ambassador at €9.99 per month for life with a referral, and Founding Member at €4.99 per month for life for the first 200 users. grai Solo is $490 per year, and the Agency Verification Protocol is $790 per year for up to 10 isolated client profiles. Componi prices are in EUR and grai prices are in USD.

### Does Componi include a deterministic cadence checker?

No. Componi generates and schedules content inside its cloud workspace with a Voice Profile, Post Engine, Content Studio, Weekly Plan, Autopilot, Engagement Inbox and Analytics. grai runs 8 structural regex rules plus a `CV >= 0.32` burstiness floor in the browser, highlights the exact spans that fail, and offers targeted repair.

### Can I use Componi for scheduling and grai for the voice check?

Yes. Use Componi to plan and publish on LinkedIn, then paste the draft into grai or the free scorer at https://grai.page/#test. grai returns the measured cadence and the failing spans. grai never connects to LinkedIn and never schedules anything.

**Checkout:** [Solo-Boutique Annual Lock ($490/yr)](https://grai.page/#tiers) | [Agency Verification Protocol ($790/yr)](https://grai.page/#tiers)
