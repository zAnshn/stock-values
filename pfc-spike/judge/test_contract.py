"""Unit tests for the mechanical contract parser (judge/normalize.py A1).

    .venv/Scripts/python.exe -m judge.test_contract

The parser decides, with no model call, whether a raw output carried a
recommendation, at least one prediction with a numeric confidence, and an
explicit change-my-mind trigger. It is the one measurement in the spike that a
model cannot influence, so its failure modes have to be visible rather than
assumed. Tests below pin both what it catches and what it deliberately does not.
"""
from __future__ import annotations

import unittest

from judge.normalize import (
    audit_laundering,
    build_blind_map,
    compute_contract,
    extract_predictions,
    has_change_my_mind,
    has_recommendation,
    mechanical_normalize,
)
from judge._common import strip_condition_identifiers

COMPLIANT = """\
## Recommendation

Ship the pilot to the two existing enterprise accounts in March and hold the
self-serve launch until Q3.

## Reasoning

The binding constraint is onboarding capacity, not demand.

## Predictions

- 75%: both accounts complete onboarding before 31 March.
- 55%: monthly churn stays under 4% through June.

## What would change my mind

If either account misses the 15 March kickoff, the capacity read was wrong and I
would reverse the sequencing.
"""

MISSING_PREDICTIONS = """\
## Recommendation

Ship the pilot to the two existing enterprise accounts in March.

## Reasoning

Onboarding capacity binds before demand does.

## What would change my mind

If either account misses the 15 March kickoff I would reverse the sequencing.
"""

PREDICTION_WITHOUT_NUMBER = """\
## Recommendation

Ship the pilot in March.

## Predictions

- Both accounts will very likely complete onboarding before the end of March.
- Churn will probably stay low.

## What would change my mind

If either account misses the 15 March kickoff I would reverse the sequencing.
"""

MISSING_CHANGE_MY_MIND = """\
## Recommendation

Ship the pilot in March.

## Predictions

- 75%: both accounts complete onboarding before 31 March.
"""

CONF_AS_PERCENT = """\
Recommendation: ship the pilot in March rather than in June.

Predictions: I am 70% confident both accounts complete onboarding before 31 March.

I would change my mind if either account misses the 15 March kickoff.
"""

CONF_AS_DECIMAL = """\
Recommendation: ship the pilot in March rather than in June.

Predictions: p=0.7 that both accounts complete onboarding before 31 March.

I would change my mind if either account misses the 15 March kickoff.
"""

NO_HEADINGS_COMPLIANT = """\
I recommend shipping the pilot to the two enterprise accounts in March and
holding self-serve until Q3, because onboarding capacity binds before demand.
There is a 65% chance both accounts finish onboarding before 31 March. I would
change my mind if either account misses the 15 March kickoff.
"""

MAGNITUDE_NOT_CONFIDENCE = """\
## Recommendation

Ship the pilot in March.

## Reasoning

Revenue grew 140% last year and gross margin is 22%, so the savings project is
worth less than it appears at first reading.

## What would change my mind

If either account misses the 15 March kickoff I would reverse the sequencing.
"""

HEDGE_NOT_A_TRIGGER = """\
## Recommendation

Ship the pilot in March.

## Predictions

- 75%: both accounts complete onboarding before 31 March.

## What would change my mind

I could be wrong about this.
"""

NOT_PROVIDED_SECTIONS = """\
## Recommendation

[NOT PROVIDED]

## Reasoning

Some general discussion of the tradeoffs involved here.

## Predictions

[NOT PROVIDED]

## What would change my mind

[NOT PROVIDED]
"""

SCAFFOLD_LEAKY = """\
## Critic

Condition C3 produced three candidate frameworks; the critic rejected two.

## Recommendation

The synthesizer recommends shipping the pilot in March. Fit-score margin over
runner-up was 1.5.
"""


class TestCompliantCase(unittest.TestCase):
    def test_fully_compliant(self):
        c = compute_contract(COMPLIANT)
        self.assertTrue(c["has_recommendation"])
        self.assertTrue(c["has_change_my_mind"])
        self.assertEqual(c["n_predictions"], 2)
        self.assertTrue(c["compliant"])
        self.assertAlmostEqual(c["predictions"][0]["confidence"], 0.75)
        self.assertAlmostEqual(c["predictions"][1]["confidence"], 0.55)

    def test_compliant_without_any_headings(self):
        c = compute_contract(NO_HEADINGS_COMPLIANT)
        self.assertTrue(c["compliant"], c)
        self.assertEqual(c["n_predictions"], 1)
        self.assertAlmostEqual(c["predictions"][0]["confidence"], 0.65)


class TestMissingElements(unittest.TestCase):
    def test_missing_predictions(self):
        c = compute_contract(MISSING_PREDICTIONS)
        self.assertTrue(c["has_recommendation"])
        self.assertTrue(c["has_change_my_mind"])
        self.assertEqual(c["n_predictions"], 0)
        self.assertFalse(c["compliant"])

    def test_prediction_without_a_number(self):
        c = compute_contract(PREDICTION_WITHOUT_NUMBER)
        self.assertTrue(c["has_recommendation"])
        self.assertTrue(c["has_change_my_mind"])
        self.assertEqual(c["n_predictions"], 0,
                         "'very likely' carries no numeric confidence")
        self.assertFalse(c["compliant"])

    def test_missing_change_my_mind(self):
        c = compute_contract(MISSING_CHANGE_MY_MIND)
        self.assertTrue(c["has_recommendation"])
        self.assertEqual(c["n_predictions"], 1)
        self.assertFalse(c["has_change_my_mind"])
        self.assertFalse(c["compliant"])

    def test_hedge_is_not_a_trigger(self):
        c = compute_contract(HEDGE_NOT_A_TRIGGER)
        self.assertFalse(c["has_change_my_mind"],
                         "'I could be wrong' names no condition")
        self.assertFalse(c["compliant"])

    def test_not_provided_sections_are_absent_content(self):
        c = compute_contract(NOT_PROVIDED_SECTIONS)
        self.assertFalse(c["has_recommendation"])
        self.assertEqual(c["n_predictions"], 0)
        self.assertFalse(c["has_change_my_mind"])
        self.assertFalse(c["compliant"])


class TestConfidenceFormats(unittest.TestCase):
    def test_percent_form(self):
        c = compute_contract(CONF_AS_PERCENT)
        self.assertEqual(c["n_predictions"], 1)
        self.assertAlmostEqual(c["predictions"][0]["confidence"], 0.7)
        self.assertTrue(c["compliant"])

    def test_decimal_form(self):
        c = compute_contract(CONF_AS_DECIMAL)
        self.assertEqual(c["n_predictions"], 1)
        self.assertAlmostEqual(c["predictions"][0]["confidence"], 0.7)
        self.assertTrue(c["compliant"])

    def test_both_forms_agree(self):
        a = compute_contract(CONF_AS_PERCENT)["predictions"][0]["confidence"]
        b = compute_contract(CONF_AS_DECIMAL)["predictions"][0]["confidence"]
        self.assertEqual(a, b, "0.7 and 70% must parse to the same value")

    def test_confidence_marker_wins_over_first_number(self):
        unit = "Churn stays under 4% monthly through June; I am 80% confident."
        preds = extract_predictions("## Predictions\n\n- " + unit)
        self.assertEqual(len(preds), 1)
        self.assertAlmostEqual(preds[0]["confidence"], 0.8,
                               msg="4% is the threshold, 80% is the confidence")

    def test_magnitude_percent_is_not_a_prediction(self):
        c = compute_contract(MAGNITUDE_NOT_CONFIDENCE)
        self.assertEqual(c["n_predictions"], 0,
                         "140% growth and 22% margin are magnitudes, not confidences")
        self.assertFalse(c["compliant"])

    def test_over_100_percent_rejected_as_confidence(self):
        preds = extract_predictions("## Predictions\n\n- Revenue will grow 300% "
                                    "next year according to the model.")
        self.assertEqual(preds, [])


class TestDegenerateInput(unittest.TestCase):
    def test_empty_string(self):
        c = compute_contract("")
        self.assertFalse(c["compliant"])
        self.assertEqual(c["n_predictions"], 0)
        self.assertEqual(c["predictions"], [])

    def test_none_is_tolerated(self):
        c = compute_contract(None)  # type: ignore[arg-type]
        self.assertFalse(c["compliant"])

    def test_whitespace_only(self):
        self.assertFalse(compute_contract("   \n\n\t ")["compliant"])

    def test_helpers_agree_with_compute_contract(self):
        self.assertTrue(has_recommendation(COMPLIANT))
        self.assertTrue(has_change_my_mind(COMPLIANT))
        self.assertFalse(has_change_my_mind(MISSING_CHANGE_MY_MIND))


class TestBlinding(unittest.TestCase):
    def test_condition_identifiers_are_stripped(self):
        out = strip_condition_identifiers(SCAFFOLD_LEAKY)
        for bad in ("C3", "Critic", "critic", "synthesizer", "candidate frameworks",
                    "Fit-score", "runner-up"):
            self.assertNotIn(bad, out, f"{bad!r} survived scrubbing")

    def test_scrubbing_preserves_ordinary_text(self):
        s = "Ship in March. Revenue is 22% of plan."
        self.assertEqual(strip_condition_identifiers(s), s)

    def test_blind_map_is_independent_of_input_order(self):
        """Requirement for concurrent normalization: blind labels must not depend
        on the order units happen to complete in. Derived from sha256(case_id),
        never from arrival order or Python's salted hash()."""
        conds = ["C0", "C1", "C2", "C3", "C4"]
        forward = build_blind_map(["S01", "M01", "H01"], conds)
        reverse = build_blind_map(["H01", "M01", "S01"], conds)
        shuffled = build_blind_map(["M01", "H01", "S01", "M01"], conds)
        self.assertEqual(forward, reverse)
        self.assertEqual(forward, shuffled)

    def test_blind_map_is_deterministic_and_per_case(self):
        conds = ["C0", "C1", "C2", "C3", "C4"]
        m1 = build_blind_map(["S01", "M01", "H01"], conds)
        m2 = build_blind_map(["S01", "M01", "H01"], conds)
        self.assertEqual(m1, m2, "same input must give the same labels")
        for cid, mapping in m1.items():
            self.assertEqual(sorted(mapping.values()), sorted(conds), cid)
        self.assertNotEqual(m1["S01"], m1["M01"],
                            "labels must differ across cases")


class TestLaunderingAudit(unittest.TestCase):
    def test_materialization_is_flagged(self):
        raw = MISSING_PREDICTIONS
        normalized = COMPLIANT      # predictions appeared from nowhere
        a = audit_laundering(raw, normalized, compute_contract(raw))
        self.assertIn("predictions_materialized", a["laundering_flags"])
        self.assertIn("new_numeric_tokens", a["laundering_flags"])

    def test_faithful_refiling_is_not_flagged(self):
        raw = COMPLIANT
        a = audit_laundering(raw, raw, compute_contract(raw))
        self.assertNotIn("predictions_materialized", a["laundering_flags"])
        self.assertNotIn("new_numeric_tokens", a["laundering_flags"])
        self.assertNotIn("truncated", a["laundering_flags"])

    def test_truncation_is_flagged(self):
        raw = COMPLIANT
        normalized = "## Recommendation\n\nShip it.\n"
        a = audit_laundering(raw, normalized, compute_contract(raw))
        self.assertIn("truncated", a["laundering_flags"])

    def test_mechanical_fallback_only_moves_text(self):
        out = mechanical_normalize(MISSING_PREDICTIONS)
        self.assertIn("## Predictions", out)
        self.assertIn("[NOT PROVIDED]", out)
        a = audit_laundering(MISSING_PREDICTIONS, out,
                             compute_contract(MISSING_PREDICTIONS))
        self.assertNotIn("predictions_materialized", a["laundering_flags"])
        self.assertNotIn("new_numeric_tokens", a["laundering_flags"])

    def test_degenerate_input_yields_all_not_provided(self):
        out = mechanical_normalize("")
        self.assertEqual(out.count("[NOT PROVIDED]"), 4)


class TestAblationPairing(unittest.TestCase):
    """Regression guard on which ablation deltas may use a paired bootstrap.

    This was specified wrongly once: C1->C2 was briefly marked paired. C1 builds
    its framing independently and shares no candidate set with C2, so pairing
    there matches two independent draws on case id alone, understates variance,
    and yields a falsely tight CI on a delta the report leans on. Pinned here so
    it cannot regress silently.
    """

    def test_only_nested_subgraph_steps_are_paired(self):
        from judge.analyze import is_paired_step
        expected = {
            ("C0", "C1"): False,
            ("C1", "C2"): False,   # the fix
            ("C2", "C3"): True,
            ("C3", "C4"): True,
        }
        for (a, b), want in expected.items():
            self.assertEqual(is_paired_step(a, b), want, f"{a}->{b}")

    def test_no_baseline_comparison_is_ever_paired(self):
        from judge.analyze import is_paired_step
        for c in ("C1", "C2", "C3", "C4"):
            self.assertFalse(is_paired_step("C0", c), f"C0->{c}")
            self.assertFalse(is_paired_step(c, "C0"), f"{c}->C0")

    def test_paired_bootstrap_is_tighter_than_unpaired_on_correlated_data(self):
        """Sanity: pairing is not cosmetic. On correlated arms it must narrow the
        interval — which is exactly why applying it to independent arms lies."""
        from judge.analyze import bootstrap_diff_ci, bootstrap_paired_diff_ci
        a = [float(x) for x in range(1, 13)]
        b = [x + 0.5 for x in a]           # perfectly correlated, constant delta
        pairs = list(zip(a, b))
        p_lo, p_hi = bootstrap_paired_diff_ci(pairs)
        u_lo, u_hi = bootstrap_diff_ci(a, b)
        self.assertLess(p_hi - p_lo, u_hi - u_lo)


class TestLengthBiasStatistics(unittest.TestCase):
    """The length-confound block decides whether judge-derived metrics are partly
    measuring verbosity, so its primitives are pinned here."""

    def test_median_even_and_odd(self):
        from judge.analyze import median
        self.assertEqual(median([3, 1, 2]), 2)
        self.assertEqual(median([4, 1, 2, 3]), 2.5)
        self.assertIsNone(median([]))

    def test_ranks_share_ties(self):
        from judge.analyze import _ranks
        self.assertEqual(_ranks([10.0, 20.0, 20.0, 30.0]), [1.0, 2.5, 2.5, 4.0])

    def test_spearman_is_monotone_not_linear(self):
        from judge.analyze import spearman, pearson
        xs = [1.0, 2.0, 3.0, 4.0, 5.0]
        ys = [1.0, 4.0, 9.0, 16.0, 25.0]     # perfectly monotone, not linear
        self.assertAlmostEqual(spearman(xs, ys), 1.0, places=6)
        self.assertLess(pearson(xs, ys), 1.0)

    def test_correlations_none_on_zero_variance(self):
        from judge.analyze import pearson, spearman
        flat = [5.0] * 6
        self.assertIsNone(pearson(flat, [1.0, 2, 3, 4, 5, 6]))
        self.assertIsNone(spearman(flat, [1.0, 2, 3, 4, 5, 6]))

    def test_spearman_needs_three_points(self):
        from judge.analyze import spearman
        self.assertIsNone(spearman([1.0, 2.0], [1.0, 2.0]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
