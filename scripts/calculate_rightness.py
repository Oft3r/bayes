#!/usr/bin/env python3
"""Bayesian calibration calculator estimating the real probability of being right.

Performs a genuine Bayesian update in log-odds space from four epistemic inputs:
declared confidence, domain expertise, emotional load / personal stakes, and
active counter-evidence search, plus an optional external base rate (--prior).

Zero external dependencies: uses only the Python 3 standard library.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import math
import sys
from typing import Any


EXPERTISE_LABELS: dict[int, str] = {
    0: "None (outside my field / hunch, rumor, or hearsay)",
    1: "Basic (elementary notions or limited exposure)",
    2: "Intermediate (articles, summaries, or moderate practice)",
    3: "Advanced (strong theoretical and practical command)",
    4: "Expert (ongoing professional or academic specialization)",
}

EMOTION_LABELS: dict[int, str] = {
    0: "None (completely indifferent to the outcome)",
    1: "Low (slight preference, does not affect mood or plans)",
    2: "Moderate (would prefer it to be true, manageable impact)",
    3: "High (money, reputation, close relationships, or major decision)",
    4: "Extreme (core identity, strong anxiety, or high life impact)",
}

CONTRA_EVIDENCE_LABELS: dict[int, str] = {
    0: "Never (only aligned sources or unchallenged belief)",
    1: "Rarely (occasionally crossed opposing views without digging in)",
    2: "Sometimes (reviewed some critiques or counter-arguments)",
    3: "Frequently (rigorously analyzed direct critiques and opposing data)",
    4: "Always (actively tried to falsify my own premise)",
}


@dataclass(frozen=True)
class BiasImpact:
    name: str
    level: str
    description: str


@dataclass(frozen=True)
class BayesBreakdown:
    prior_percent: float
    prior_odds: float
    effective_confidence_percent: float
    epistemic_reliability_gamma: float
    bf_confidence: float
    bf_base_overconfidence: float
    bf_dunning_kruger: float
    bf_emotion: float
    bf_confirmation: float
    bf_expertise_rigor: float
    bf_falsification: float
    bf_biases_combined: float
    posterior_odds: float


@dataclass(frozen=True)
class CalibrationResult:
    claim: str | None
    confidence: float
    expertise: int
    emotion: int
    contra_evidence: int
    prior: float
    real_probability: int
    real_probability_exact: float
    gap: int
    gap_exact: float
    verdict_tier: str
    diagnostic_message: str
    actionable_tip: str
    what_if_rigorous_probability: int
    breakdown: BayesBreakdown
    biases: list[BiasImpact]
    legacy_linear_probability: int


def _logit(p: float) -> float:
    return math.log(p / (1.0 - p))


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def validate_inputs(
    confidence: float,
    expertise: int,
    emotion: int,
    contra_evidence: int,
    prior: float = 50.0,
) -> None:
    if not (10.0 <= confidence <= 100.0):
        raise ValueError("confidence must be between 10 and 100.")
    if expertise not in range(0, 5):
        raise ValueError("expertise must be an integer between 0 and 4.")
    if emotion not in range(0, 5):
        raise ValueError("emotion must be an integer between 0 and 4.")
    if contra_evidence not in range(0, 5):
        raise ValueError("contra_evidence must be an integer between 0 and 4.")
    if not (1.0 <= prior <= 99.0):
        raise ValueError("prior must be between 1 and 99.")


def legacy_linear_probability(
    confidence: float,
    expertise: int,
    emotion: int,
    contra_evidence: int,
) -> int:
    """Original linear heuristic from the Am I Right Android app (reference only)."""
    overconf = 0.15 + (emotion * 0.04) + max(0.0, (2 - expertise) * 0.03)
    corr_bias = emotion * 0.03
    contra_bonus = contra_evidence * 0.02
    exp_bonus = expertise * 0.02
    real = _clamp(
        confidence
        - (overconf * 100.0)
        + (contra_bonus * 100.0)
        + (exp_bonus * 100.0)
        - (corr_bias * 100.0),
        5.0,
        98.0,
    )
    return int(round(real))


def compute_bias_impacts(
    confidence: float,
    expertise: int,
    emotion: int,
    contra_evidence: int,
) -> list[BiasImpact]:
    confirmation_level = (
        "HIGH"
        if contra_evidence <= 1
        else ("LOW" if contra_evidence >= 3 else "MEDIUM")
    )
    motivated_level = (
        "HIGH" if emotion >= 3 else ("LOW" if emotion <= 1 else "MEDIUM")
    )
    overconfidence_level = (
        "HIGH"
        if (confidence >= 80.0 or emotion >= 3)
        else ("LOW" if (confidence <= 40.0 and emotion <= 1) else "MEDIUM")
    )
    dk_level = (
        "HIGH" if expertise <= 1 else ("LOW" if expertise >= 3 else "MEDIUM")
    )

    return [
        BiasImpact(
            name="Confirmation Bias",
            level=confirmation_level,
            description=(
                "Tendency to seek, notice, or overweight information that confirms a prior belief."
            ),
        ),
        BiasImpact(
            name="Motivated Reasoning",
            level=motivated_level,
            description=(
                "Influence of desires, emotions, personal stakes, or identity on judgment."
            ),
        ),
        BiasImpact(
            name="Overconfidence",
            level=overconfidence_level,
            description=(
                "Systematic gap between subjective certainty and empirical accuracy."
            ),
        ),
        BiasImpact(
            name="Dunning-Kruger Effect",
            level=dk_level,
            description=(
                "Metacognitive mismatch between actual domain mastery and perceived certainty."
            ),
        ),
    ]


def _build_diagnostic(
    real_prob: int,
    gap: int,
    expertise: int,
    emotion: int,
    contra_evidence: int,
) -> tuple[str, str, str]:
    if real_prob >= 70:
        tier = "HIGH"
    elif real_prob >= 50:
        tier = "MODERATE"
    else:
        tier = "LOW"

    if gap < -20:
        msg = (
            f"High overconfidence alert ({gap} pts): your declared certainty is "
            "substantially higher than the calibrated probability. "
        )
        causes: list[str] = []
        if expertise <= 1:
            causes.append("low direct domain knowledge")
        if emotion >= 3:
            causes.append("high emotional load or personal stakes")
        if contra_evidence <= 1:
            causes.append("limited counter-evidence search")
        if causes:
            msg += "The main drivers inflating your certainty are: " + ", ".join(causes) + "."
        else:
            msg += "Your intuition is running well ahead of your current epistemic grounding."
    elif gap < -5:
        msg = (
            f"Moderate calibration gap ({gap} pts): your confidence runs ahead of your "
            "current epistemic support. Reviewing counter-arguments and cooling personal "
            "attachment will bring your estimate closer to reality."
        )
    elif -5 <= gap <= 5:
        msg = (
            "Well-calibrated judgment: your declared confidence aligns closely with "
            "the Bayesian calibrated estimate for your current profile."
        )
    else:
        msg = (
            f"Prudent judgment (+{gap} pts): your caution or epistemic rigor supports a "
            "slightly higher probability than your conservative initial estimate."
        )

    tips: list[str] = []
    if contra_evidence <= 2:
        tips.append(
            "actively look for at least two strong arguments or data points that contradict your stance"
        )
    if expertise <= 1:
        tips.append(
            "check a primary source or someone with direct domain experience rather than relying on intuition or hearsay"
        )
    if emotion >= 2:
        tips.append(
            "ask what you would conclude if this exact situation applied to a stranger with zero personal impact on you"
        )
    if not tips:
        tips.append(
            "define in advance what specific evidence would make you change your mind to stay calibrated"
        )

    actionable_tip = "Recommended next step: " + "; ".join(tips) + "."
    return tier, msg, actionable_tip


def calculate_bayesian_rightness(
    confidence: float,
    expertise: int,
    emotion: int,
    contra_evidence: int,
    prior: float = 50.0,
    claim: str | None = None,
) -> CalibrationResult:
    """Calculate the Bayesian calibrated probability of being right."""
    validate_inputs(confidence, expertise, emotion, contra_evidence, prior)

    # 1. Cromwell's Rule: strictly increasing compression onto (0.025, 0.975),
    #    with an exact fixed point at 50%. Prevents infinite odds at 100%.
    c_eff = 0.025 + 0.95 * (confidence / 100.0)
    raw_log_odds = _logit(c_eff)

    # 2. Epistemic reliability slope gamma in [0.18, 0.90]:
    #    how much genuine Bayesian diagnostic signal your subjective certainty carries.
    gamma = _clamp(
        0.58 + 0.07 * (expertise - 2) - 0.055 * (emotion - 1) + 0.035 * (contra_evidence - 1),
        0.18,
        0.90,
    )

    # 3. Directional cognitive bias & epistemic rigor log-Bayes Factors (ln BF):
    ln_bf_base = -0.10
    ln_bf_dk = -0.20 * max(0, 2 - expertise)
    ln_bf_emotion = -0.15 * emotion
    ln_bf_confirm = -0.11 * max(0, 2 - contra_evidence)
    ln_bf_expertise = 0.06 * max(0, expertise - 2)
    ln_bf_falsification = 0.06 * max(0, contra_evidence - 2)

    ln_bf_biases = (
        ln_bf_base
        + ln_bf_dk
        + ln_bf_emotion
        + ln_bf_confirm
        + ln_bf_expertise
        + ln_bf_falsification
    )

    # 4. Bayes' Theorem in log-odds form:
    #    logit(P_post) = logit(P_prior) + gamma * logit(c_eff) + ln(BF_biases)
    p0 = prior / 100.0
    prior_log_odds = _logit(p0)
    ln_bf_confidence = gamma * raw_log_odds
    post_log_odds = prior_log_odds + ln_bf_confidence + ln_bf_biases

    post_prob_exact = round(_sigmoid(post_log_odds) * 100.0, 1)
    post_prob_int = int(round(post_prob_exact))
    gap_exact = round(post_prob_exact - confidence, 1)
    gap_int = post_prob_int - int(round(confidence))

    # Counterfactual reference: probability if the stance held up after cooling
    # emotion (E=0) and actively searching for counter-evidence (V=4).
    if emotion > 0 or contra_evidence < 4:
        gamma_rigor = _clamp(
            0.58 + 0.07 * (expertise - 2) - 0.055 * (0 - 1) + 0.035 * (4 - 1),
            0.18,
            0.90,
        )
        ln_bf_rigor = (
            ln_bf_base
            + ln_bf_dk
            + 0.06 * max(0, expertise - 2)
            + 0.06 * (4 - 2)
        )
        what_if_prob = int(
            round(_sigmoid(prior_log_odds + gamma_rigor * raw_log_odds + ln_bf_rigor) * 100.0)
        )
    else:
        what_if_prob = post_prob_int

    breakdown = BayesBreakdown(
        prior_percent=round(prior, 1),
        prior_odds=round(math.exp(prior_log_odds), 3),
        effective_confidence_percent=round(c_eff * 100.0, 1),
        epistemic_reliability_gamma=round(gamma, 3),
        bf_confidence=round(math.exp(ln_bf_confidence), 3),
        bf_base_overconfidence=round(math.exp(ln_bf_base), 3),
        bf_dunning_kruger=round(math.exp(ln_bf_dk), 3),
        bf_emotion=round(math.exp(ln_bf_emotion), 3),
        bf_confirmation=round(math.exp(ln_bf_confirm), 3),
        bf_expertise_rigor=round(math.exp(ln_bf_expertise), 3),
        bf_falsification=round(math.exp(ln_bf_falsification), 3),
        bf_biases_combined=round(math.exp(ln_bf_biases), 3),
        posterior_odds=round(math.exp(post_log_odds), 3),
    )

    biases = compute_bias_impacts(confidence, expertise, emotion, contra_evidence)
    tier, diagnostic, tip = _build_diagnostic(
        post_prob_int, gap_int, expertise, emotion, contra_evidence
    )
    legacy_prob = legacy_linear_probability(
        confidence, expertise, emotion, contra_evidence
    )

    return CalibrationResult(
        claim=claim,
        confidence=round(confidence, 1),
        expertise=expertise,
        emotion=emotion,
        contra_evidence=contra_evidence,
        prior=round(prior, 1),
        real_probability=post_prob_int,
        real_probability_exact=post_prob_exact,
        gap=gap_int,
        gap_exact=gap_exact,
        verdict_tier=tier,
        diagnostic_message=diagnostic,
        actionable_tip=tip,
        what_if_rigorous_probability=what_if_prob,
        breakdown=breakdown,
        biases=biases,
        legacy_linear_probability=legacy_prob,
    )


def format_markdown(res: CalibrationResult) -> str:
    gap_sign = f"+{res.gap}" if res.gap > 0 else f"{res.gap}"
    b = res.breakdown
    lines = [
        "### Bayesian Calibration Result",
    ]
    if res.claim:
        lines.append(f"> **Claim / decision:** {res.claim}")
    lines.extend(
        [
            "",
            f"- **Estimated real probability of being right:** **{res.real_probability}%** "
            f"(exact: {res.real_probability_exact}%, tier: **{res.verdict_tier}**)",
            f"- **Declared initial confidence:** {res.confidence:g}%",
            f"- **Bias gap:** {gap_sign} pts",
            f"- **Posterior odds:** {b.posterior_odds}:1 (from {b.prior_percent:g}% prior → {b.prior_odds}:1)",
            "",
            "#### Applied Scores",
            f"1. **Initial confidence:** {res.confidence:g}% (Cromwell effective: {b.effective_confidence_percent}%)",
            f"2. **Domain expertise (`{res.expertise}/4`):** {EXPERTISE_LABELS[res.expertise]}",
            f"3. **Emotional load / stakes (`{res.emotion}/4`):** {EMOTION_LABELS[res.emotion]}",
            f"4. **Counter-evidence search (`{res.contra_evidence}/4`):** {CONTRA_EVIDENCE_LABELS[res.contra_evidence]}",
            "",
            "#### Bayes Factors Breakdown",
            f"- **Epistemic reliability (γ):** `{b.epistemic_reliability_gamma}` → **Confidence BF:** `×{b.bf_confidence}`",
            f"- **Combined bias & rigor BF:** `×{b.bf_biases_combined}` "
            f"(base `×{b.bf_base_overconfidence}`, Dunning-Kruger `×{b.bf_dunning_kruger}`, "
            f"emotion `×{b.bf_emotion}`, confirmation `×{b.bf_confirmation}`, "
            f"expertise `×{b.bf_expertise_rigor}`, falsification `×{b.bf_falsification}`)",
            "",
            "#### Cognitive Bias Profile",
        ]
    )
    for bias in res.biases:
        lines.append(f"- **{bias.name}:** `{bias.level}` — {bias.description}")

    lines.extend(
        [
            "",
            "#### Diagnosis",
            res.diagnostic_message,
            "",
            res.actionable_tip,
        ]
    )
    if res.what_if_rigorous_probability > res.real_probability:
        lines.append(
            f"- *Counterfactual reference:* if your stance held up after cooling emotional "
            f"attachment (`0/4`) and actively seeking counter-evidence (`4/4`), the probability "
            f"would rise to **{res.what_if_rigorous_probability}%**."
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Calculate the Bayesian calibrated probability of being right from "
            "confidence, expertise, emotional load, and counter-evidence search."
        )
    )
    parser.add_argument(
        "--confidence",
        type=float,
        required=True,
        help="Declared initial confidence in percent (10 to 100).",
    )
    parser.add_argument(
        "--expertise",
        type=int,
        required=True,
        choices=range(0, 5),
        help="Domain knowledge level (0=None .. 4=Expert).",
    )
    parser.add_argument(
        "--emotion",
        type=int,
        required=True,
        choices=range(0, 5),
        help="Emotional load or personal stakes (0=None .. 4=Extreme).",
    )
    parser.add_argument(
        "--contra-evidence",
        type=int,
        required=True,
        choices=range(0, 5),
        help="Counter-evidence search level (0=Never .. 4=Always).",
    )
    parser.add_argument(
        "--prior",
        type=float,
        default=50.0,
        help="Optional external base rate in percent (1 to 99, default: 50).",
    )
    parser.add_argument(
        "--claim",
        type=str,
        default=None,
        help="Optional short summary of the claim or decision being evaluated.",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format (default: markdown).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = calculate_bayesian_rightness(
            confidence=args.confidence,
            expertise=args.expertise,
            emotion=args.emotion,
            contra_evidence=args.contra_evidence,
            prior=args.prior,
            claim=args.claim,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        payload: dict[str, Any] = asdict(result)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
