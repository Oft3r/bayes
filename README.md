# `bayes` — Bayesian Calibration Agent Skill

An Agent Skill (compatible with **Antigravity**, **Gemini CLI**, and standard `SKILL.md` agent setups) that runs a 4-step cognitive and Bayesian calibration interview to estimate the real percentage probability that your belief, hunch, or decision is right.

Works even when you have **no formal evidence or statistics**—accounting for **overconfidence**, the **Dunning-Kruger effect**, **emotional load / motivated reasoning**, and **confirmation bias** using a deterministic Python calculator in log-odds space.

## Repository Structure

```text
bayes/
├── SKILL.md                        # Agent Skill instructions & 4-step rubric
├── scripts/
│   └── calculate_rightness.py      # Zero-dependency Python 3 Bayesian calculator
├── references/
│   └── math_model.md               # Log-odds derivation & empirical benchmarks
├── tests/
│   └── test_calculate_rightness.py # Unit, calibration, monotonicity & CLI tests
├── .gitignore
└── README.md
```

## Installation

Copy or clone the `bayes/` directory into your skills location:

- **Workspace-scoped (Antigravity / Agent Skills):**
  ```bash
  .agents/skills/bayes/
  ```
- **Global user-scoped (Antigravity / Gemini):**
  ```bash
  ~/.gemini/config/skills/bayes/
  ```

## How It Works

Invoke the skill in chat (for example: *"Use the `bayes` skill to check if I'm right about..."*). The agent asks **four quick questions one by one** (reply with a single number or explain in your own words):

1. **Initial confidence (`10%–100%`)** — How sure do you feel right now?
2. **Domain knowledge (`0–4`)** — From pure hunch/hearsay (`0`) to active domain expert (`4`).
3. **Emotional load & stakes (`0–4`)** — From indifferent (`0`) to major financial/identity impact (`4`).
4. **Counter-evidence search (`0–4`)** — From never challenged (`0`) to actively trying to falsify your own premise (`4`).

Then the agent runs `scripts/calculate_rightness.py` and returns:
- Your **calibrated probability (%)** and bias gap vs. initial confidence
- **Bayes Factors breakdown** (epistemic reliability $\gamma$, confidence BF, combined bias BF, posterior odds)
- **Cognitive bias profile** (`Confirmation Bias`, `Motivated Reasoning`, `Overconfidence`, `Dunning-Kruger Effect`)
- **Actionable next steps** tailored to your decision, plus a counterfactual estimate

## Standalone CLI Usage

Requires Python 3.10+ (standard library only, no `pip install` needed):

```bash
python3 scripts/calculate_rightness.py \
  --confidence 85 \
  --expertise 0 \
  --emotion 3 \
  --contra-evidence 0 \
  --claim "Heard from a friend of a friend and I'm sure it will happen"
```

Pass `--format json` for structured output, or `--prior <1..99>` if you have a verifiable external base rate (defaults to `50%`).

## Running Tests

```bash
python3 -W error -m unittest discover -s tests -v
```

## Mathematical Overview

Rather than subtracting fixed percentage points, the calculator performs a Bayesian update in log-odds space using Cromwell's Rule, an epistemic reliability slope $\gamma \in [0.18, 0.90]$, and multiplicative Bayes Factors calibrated against classic overconfidence and metacognition studies (Lichtenstein & Fischhoff 1977, BIT 2018, Dunning & Kruger 1999). See [references/math_model.md](./references/math_model.md) for the full derivation.
