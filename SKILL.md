---
name: bayes
description: >-
  Guides the user through a 4-step cognitive and Bayesian calibration interview
  to estimate the real percentage probability that their belief, hunch, or
  decision is right, accounting for overconfidence, Dunning-Kruger, emotional
  load / motivated reasoning, and confirmation bias. Use when the user invokes
  the bayes skill or asks to check whether they are right, calibrate a belief
  or decision (with or without formal evidence), or spot cognitive biases.
---

# Bayes — Bayesian Decision & Belief Calibrator

This skill guides the user through a structured **4-step interview** (one question per turn) and executes the deterministic Python calculator [calculate_rightness.py](./scripts/calculate_rightness.py) to estimate the calibrated Bayesian probability of being right.

It works for any belief, prediction, or decision—even when the user has **no formal data or hard evidence** (for example, a hunch, hearsay, a workplace call, or a conviction backed by subjective judgment).

## Mandatory Rules

1. **Match the user's language:** Always conduct the interview, adapt the options, and present the final results in the language the user is writing in.
2. **One question per turn:** Ask exactly **one question per message** across Steps 1 to 4 in order. Do not bundle multiple steps unless the user has already provided explicit numeric values for all four inputs.
3. **Always show the numbered `0–4` scale in Steps 2, 3, and 4:** Present all five numbered options (`0` to `4`) briefly tailored to the user's claim, inviting them to reply with a single number (`0`–`4`) for speed—or describe their situation in their own words if they are unsure which level fits.
4. **Never compute the percentage mentally:** Once all four inputs are collected, **always execute** [calculate_rightness.py](./scripts/calculate_rightness.py) to obtain the exact percentage, Bayes Factors, and bias profile.
5. **Score free-text answers honestly:** When the user describes their situation instead of picking a number, map it rigorously to the rubric below and display the chosen scores in the final report so the user can adjust any input and recalculate.
6. **Do not invent base rates (`--prior`):** Keep the default neutral prior (`50%`) unless the user explicitly provides a verifiable external base rate (e.g., an observed historical win rate or statistical frequency).

---

## Interview Flow (4 Steps)

### Setup (only if the claim is missing)
If the user has not yet stated what belief, prediction, or decision they want to evaluate, ask them in one sentence to describe it before starting Step 1. If they already stated it, confirm the claim in one short line and proceed directly to **Step 1**.

---

### Step 1 of 4 — Initial Confidence (`confidence`: 10 to 100)
Ask the user (briefly tailored to their claim):
> **Step 1/4 — Initial confidence:** From `10%` to `100%`, how sure do you currently feel that you are right? *(Reply with a percentage directly, or describe it in your own words: `10%` = very doubtful, `50%` = coin flip, `75%` = fairly likely, `90–100%` = almost or completely certain).*

**Scoring guide for free-text replies:**
- "Completely sure / no doubt" → `95` or `100`
- "Very sure / almost certain" → `85`–`90`
- "Fairly sure / I think so" → `70`–`80`
- "Leaning slightly toward yes" → `60`
- "Fifty-fifty / not sure" → `50`
- "Pretty doubtful / unlikely" → `20`–`35`
- "Almost ruled out" → `10`–`15`

---

### Step 2 of 4 — Domain Knowledge (`expertise`: 0 to 4)
Always display the numbered `0–4` scale (tailoring the examples to the user's topic):
> **Step 2/4 — Domain knowledge:** How much do you truly know about this topic, and where does your belief come from? *(Reply with a number `0`–`4`, or describe it if you aren't sure which fits):*
> - `0` — **None:** outside your field; pure hunch, rumor, isolated anecdote, or hearsay ("heard from a friend of a friend").
> - `1` — **Basic:** elementary notions, casual remarks, or very limited direct exposure.
> - `2` — **Intermediate:** you have read solid articles/summaries or have moderate practical experience.
> - `3` — **Advanced:** strong command of both theory and practice, with verifiable track record.
> - `4` — **Expert:** ongoing professional or academic specialization in this exact domain.

---

### Step 3 of 4 — Emotional Load & Personal Stakes (`emotion`: 0 to 4)
Always display the numbered `0–4` scale (tailoring the wording to the user's topic):
> **Step 3/4 — Emotional load & stakes:** How emotionally invested are you, or how much would being right or wrong affect you? *(Reply with a number `0`–`4`, or describe it if you aren't sure which fits):*
> - `0` — **None:** you are completely indifferent to the outcome; zero personal impact.
> - `1` — **Low:** very slight preference; does not affect your mood or plans.
> - `2` — **Moderate:** you would prefer it to be true, or have moderate personal interest.
> - `3` — **High:** involves money, reputation, close relationships, stress, or an important decision.
> - `4` — **Extreme:** touches core identity, strong fear/anxiety, or major life impact.

---

### Step 4 of 4 — Counter-Evidence Search (`contra_evidence`: 0 to 4)
Always display the numbered `0–4` scale (tailoring the wording to the user's topic):
> **Step 4/4 — Counter-evidence:** How actively have you looked for arguments, data, or warning signs that contradict your view? *(Reply with a number `0`–`4`, or describe it if you aren't sure which fits):*
> - `0` — **Never:** unchallenged belief, or you only read/hear things aligned with your view.
> - `1` — **Rarely:** came across a dissenting view in passing without examining it seriously.
> - `2` — **Sometimes:** occasionally looked into critiques or an opposing perspective.
> - `3` — **Frequently:** rigorously examined direct critiques and opposing sources.
> - `4` — **Always:** actively tried to falsify your own premise using the strongest counter-evidence available.

---

## Step 5 — Run the Calculator & Present Results

Once all four values are ready, run the bundled script:

```bash
python3 <SKILL_DIR>/scripts/calculate_rightness.py \
  --confidence <10..100> \
  --expertise <0..4> \
  --emotion <0..4> \
  --contra-evidence <0..4> \
  --claim "<short summary of the claim>" \
  --format json
```

*(Only pass `--prior <1..99>` if the user explicitly provided an objective external base rate).*

### Formatting the Final Response

Use the exact values returned by the JSON output (never alter the math) and present a clear, concise report in the user's language:

1. **Headline verdict:** Highlight `real_probability%` (plus `real_probability_exact%` and `verdict_tier`), compared against `confidence%` and the bias `gap` (in pts).
2. **Applied scores (transparent):** List the four scores mapped from their answers and note that they can tweak any score to recalculate immediately.
3. **Bayesian breakdown:** Briefly explain how the odds moved using `epistemic_reliability_gamma`, `bf_confidence`, `bf_biases_combined`, and `posterior_odds` (read [references/math_model.md](./references/math_model.md) only if the user asks for full equations).
4. **Cognitive bias profile:** Show the four entries in `biases` with their severity (`HIGH` / `MEDIUM` / `LOW`, localized to the user's language).
5. **Actionable next step:** Combine `diagnostic_message`, `actionable_tip`, and the counterfactual `what_if_rigorous_probability` with 1–2 concrete checks tailored specifically to the user's decision or claim.

---

## Recalculation & References

- If the user adjusts any score or brings new counter-evidence, re-run [calculate_rightness.py](./scripts/calculate_rightness.py) with the updated inputs and show the before/after delta.
- For the full Bayesian log-odds derivation and empirical calibration benchmarks (Lichtenstein & Fischhoff 1977, BIT 2018, Dunning & Kruger 1999), see [references/math_model.md](./references/math_model.md).
