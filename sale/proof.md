# How Agencies Prove a Draft Is Not AI Slop: the 4-Step Protocol and Public Registry

> **Protocol page updated:** 2026-12-02
> **Registry state verified:** 2026-11-12
> **Canonical URL:** https://grai.page/proof

**Direct Answer:** A screenshot from GPTZero does not survive a client dispute: it is an image of an opinion, from a tool the client did not choose, about a text it cannot verify. The grai proof protocol ends the argument with a receipt instead. The agency calibrates the client's Voice DNA from 5 to 20 published posts and gates every draft locally against the nine structural rules and the burstiness floor. The seal commits to the SHA-256 of the exact text, signs the metadata with ECDSA P-256, and lands as a live link at `grai.page/verify/:hash`. Zero client prose is stored on our servers. That privacy boundary is the product.

---

## 1. The Three Public Reference Records

| Record | Client Reference | Verdict & Score | Metrics | Signature Status | Live Receipt URL |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **01. Plain Human Cadence** | Paul Graham, Write Simply (synthetic demo record, no endorsement) | **VERIFIED** (`100/100`) | `8 of 8` rules passed, `CV >= 0.32` | Signed ECDSA P-256 (`grai-seal-1`) | https://grai.page/verify/4a4cb85cd0cb46b46959e69e6ab39c99da4da5f3afae4e6258e320d1dbe378be |
| **02. Rejected AI Template** | Generic AI LinkedIn Template | **FAILED_CADENCE** (`34/100`) | `5 of 8` rules passed, `CV 0.14` (below `0.32` floor) | `not_issued_failed_gate` (unsigned by rule) | https://grai.page/verify/bae6d7849c6cef2f8a3846f078147620fd3e01eb6edbf602ffe3d4913af49c30 |
| **03. Executive Calibrated Draft** | Executive Calibrated Draft, Agency Protocol | **VERIFIED** (`100/100`) | `8 of 8` rules passed, `CV >= 0.32` | Signed ECDSA P-256 (`grai-seal-1`) | https://grai.page/verify/398ec41412a09deaa39c766e48e4176355d95fc9f6a5f0b5b26b3b51e6fc01f2 |

> **Note:** Record 01 is a synthetic reference sample written in a short declarative register, not a direct quotation from Paul Graham.

---

## 2. The 4-Step Proof Workflow

The protocol is four moves, one sitting for setup, seconds per draft afterwards.

1. **Calibrate.** Paste the client's last 5 to 20 published posts into the Voice DNA profiler. Ten minutes, one sitting. The output is a measured profile on your machine, not a paragraph of preferences. The Agency licence keeps up to 10 client profiles isolated from each other.
2. **Gate.** Every draft runs locally through the nine structural rules, the `CV >= 0.32` burstiness floor and the Unicode integrity gate before the client ever sees it. Failed spans come back with the rule name attached. The mechanics are documented at [grai.page/how-it-works](https://grai.page/how-it-works).
3. **Prove.** Print the A4 Client Voice DNA Dossier and seal the draft. The seal commits to the SHA-256 of the exact text and signs the metadata with ECDSA P-256 under the active protocol key. Fail the gate and there is no signature at all.
4. **Verify.** The client opens `grai.page/verify/:hash`: public URL, no login, no account, no prose. Score, CV against the floor, rule count, signature status. The receipt stays live for as long as the record exists.

---

## 3. How Zero-Prose Verification Works

When a ghostwriting studio or executive team seals a draft under the Agency Verification Protocol, the worker audits the text in volatile memory against the eight structural rules and the `CV >= 0.32` sentence-length burstiness floor.

If the draft passes, the server signs the metadata commitment with ECDSA P-256 and writes only the SHA-256 hash, the score, the CV, the rule count, and the agency reference to the registry. If a draft fails the gate, the server refuses to issue a cryptographic signature (`not_issued_failed_gate`). In both cases, the client prose is discarded immediately after the hash is computed.

---

## 4. Agency Unit Economics

A ghostwriting retainer on one executive voice runs $2,000 to $3,000 per month, and the objection that kills it is soft: the latest draft sounds like ChatGPT. Words do not answer that objection. A receipt does.

The Agency Verification Protocol costs $790 per year, which is less than half of one month of the retainer it protects. One saved renewal pays for the protocol for the year. One lost retainer costs $24,000 to $36,000 in twelve months of billings, plus the replacement cost of the client.

Start with the [Agency Pilot](https://grai.page/pilot) if one client is enough to test the workflow first. The onboarding path for boutique studios is documented at [grai vs. LinkedIn ghostwriters](https://grai.page/vs/linkedin-ghostwriters).

---

## 5. Frequently Asked Questions

### Does the registry ever show client prose?

No. Every field stored is a number, a hash or a signature status: the SHA-256 commitment, the score, the CV, the rule count and the agency reference. The draft text is discarded in RAM after the hash is computed. That boundary is the product.

### What does a client actually see on the receipt?

The score out of 100, the sentence-length CV against the 0.32 floor, the 9-of-9 rule count, the ECDSA P-256 signature status with the key id and the issue date. No text, no draft, no profile details.

### What happens when a draft fails the gate?

No signature. The worker returns the flagged rules and records no prose; the failed record is marked `not_issued_failed_gate` by protocol rule. Record 02 above is exactly that: a rejected AI template at 34/100, CV 0.14, unsigned on purpose, so anyone can see what a failure looks like.

---

**Checkout:** [Solo-Boutique Annual Lock ($490/yr)](https://buy.stripe.com/fZueV74O451vgOZ47Zds406) | [Agency Verification Protocol ($790/yr)](https://buy.stripe.com/dRmfZb2FWalP42d5c3ds402) | [Agency Annual ($790/yr)](https://buy.stripe.com/dRmfZb2FWalP42d5c3ds402)

**Related:** [How the engine works](https://grai.page/how-it-works) | [Buyer FAQ](https://grai.page/faq) | [Agency Pilot](https://grai.page/pilot) | [grai vs. AI detectors](https://grai.page/vs/ai-detectors)
