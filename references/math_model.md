# Mathematical Model — Bayesian Calibration (`bayes`)

This document details the equations implemented in [calculate_rightness.py](../scripts/calculate_rightness.py), their empirical calibration targets, and why a log-odds Bayesian update outperforms a linear point-subtraction heuristic.

---

## 1. Bayesian Formulation in Log-Odds Space

Let $R$ denote the hypothesis "I am right" and $\neg R$ "I am wrong". The user supplies four inputs:

- $C \in [10, 100]$: declared subjective confidence (%).
- $X \in \{0, 1, 2, 3, 4\}$: domain expertise.
- $E \in \{0, 1, 2, 3, 4\}$: emotional load / personal stakes.
- $V \in \{0, 1, 2, 3, 4\}$: active counter-evidence search.
- $P_0 \in [1, 99]$ *(optional, default $50\%$)*: external base-rate prior.

### Step 1 — Cromwell's Rule (Strictly Increasing Compression)
Under Cromwell's Rule (Dennis Lindley), contingent beliefs should never be assigned exact probability $0$ or $1$ because infinite odds cannot be updated by finite evidence. We map $C$ symmetrically around $50\%$ onto $(0.025, 0.975)$ while preserving strict monotonicity:

$$c_{\text{eff}} = 0.025 + 0.95 \cdot \frac{C}{100} \in [0.12,\, 0.975]$$

$$\operatorname{logit}(c_{\text{eff}}) = \ln\left(\frac{c_{\text{eff}}}{1 - c_{\text{eff}}}\right)$$

### Step 2 — Epistemic Reliability Slope ($\gamma$)
Feeling "85% certain" carries far more diagnostic Bayesian weight for a calm specialist who tests counter-arguments than for an emotionally invested novice acting on hearsay. The reliability slope $\gamma \in [0.18, 0.90]$ scales subjective log-odds according to epistemic quality:

$$\gamma = \operatorname{clip}_{[0.18,\, 0.90]}\Big(0.58 + 0.07(X - 2) - 0.055(E - 1) + 0.035(V - 1)\Big)$$

The Bayes Factor contributed by calibrated subjective confidence is:

$$\text{BF}_{\text{confidence}} = \exp\Big(\gamma \cdot \operatorname{logit}(c_{\text{eff}})\Big)$$

### Step 3 — Directional Bias & Epistemic Rigor Bayes Factors
Each cognitive bias or rigor factor updates the odds multiplicatively (additively in log-odds):

| Component | $\ln(\text{BF})$ | $\text{BF}$ Range | Epistemic Meaning |
| :--- | :--- | :--- | :--- |
| Base human overconfidence | $-0.10$ | $0.905$ | Baseline human overconfidence (Lichtenstein & Fischhoff 1977) |
| Dunning-Kruger ($X < 2$) | $-0.20 \cdot \max(0, 2 - X)$ | $0.670 \text{ to } 1.000$ | Metacognitive gap from low domain mastery |
| Motivated reasoning ($E$) | $-0.15 \cdot E$ | $0.549 \text{ to } 1.000$ | Distortion from personal stakes, identity, or emotion |
| Confirmation bias ($V < 2$) | $-0.11 \cdot \max(0, 2 - V)$ | $0.803 \text{ to } 1.000$ | Unchallenged belief / selective filtering |
| Expert calibration ($X > 2$) | $+0.06 \cdot \max(0, X - 2)$ | $1.000 \text{ to } 1.127$ | Offsets mild underconfidence in high performers (Dunning & Kruger 1999) |
| Active falsification ($V > 2$) | $+0.06 \cdot \max(0, V - 2)$ | $1.000 \text{ to } 1.127$ | Positive evidence from surviving active refutation attempts |

### Step 4 — Bayes' Theorem Update
With prior $p_0 = P_0 / 100$ ($\operatorname{logit}(p_0) = 0$ when $P_0 = 50\%$):

$$\operatorname{logit}(P_{\text{post}}) = \operatorname{logit}(p_0) + \gamma \cdot \operatorname{logit}(c_{\text{eff}}) + \sum_i \ln(\text{BF}_i)$$

$$P_{\text{real}} = \frac{1}{1 + e^{-\operatorname{logit}(P_{\text{post}})}} \times 100\%$$

---

## 2. Empirical Calibration Benchmarks

| Scenario | Inputs $(C, X, E, V)$ | Empirical Benchmark | Model Output |
| :--- | :--- | :--- | :--- |
| Default moderate profile | $(80, 2, 2, 2)$ | Legacy heuristic: `59%` | **`58.1%` (`58%`)** |
| General public at 100% | $(100, 2, 1, 1)$ | BIT (2018): `~85%` / L&F (1977): `~80%` | **`85.4%` (`85%`)** |
| Cognitive tests (90%, low emotion) | $(90, 2, 0, 1)$ | Cognitive studies: `~75%` | **`74.2%` (`74%`)** |
| Cognitive tests (80%, low emotion) | $(80, 2, 0, 1)$ | Academic tests: `~65%` | **`64.8%` (`65%`)** |
| Calibrated expert at 100% | $(100, 4, 0, 4)$ | Weather forecasters: `~95%` | **`96.7%` (`97%`)** |
| Hearsay + high stakes + no checks | $(85, 0, 3, 0)$ | High-bias hunch | **`33.2%` (`33%`)** |
| Prudent low confidence | $(30, 2, 2, 2)$ | Avoids linear collapse (`9%`) | **`30.0%` (`30%`)** |

---

## 3. Improvements Over a Linear Heuristic

1. **True multiplicative odds updating:** Probabilities stay naturally bounded inside $(0\%, 100\%)$ without arbitrary hard clamping (`[5, 98]`), and evidence scales proportionally with prior certainty.
2. **No distortion on humble estimates:** Low declared confidence (e.g., `30%`) is no longer pushed arbitrarily downward toward `5–9%`.
3. **Dynamic motivated reasoning:** Motivated reasoning severity tracks emotional load (`<= 1` → `LOW`, `2` → `MEDIUM`, `>= 3` → `HIGH`) instead of staying fixed.
4. **Optional external base rate (`--prior`):** Defaults to a neutral `50%` prior when no hard statistics exist, while seamlessly integrating real base rates when known.
