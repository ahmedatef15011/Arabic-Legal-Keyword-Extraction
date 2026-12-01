import unittest

import pandas as pd

from src.evaluation import evaluate, exact_scores, tfidf, top
from src.phase1 import eligible_rows


class EvaluationTests(unittest.TestCase):
    def test_first_eligible_duplicate_survives(self):
        keys = pd.Series(["عقد العمل"] * 3)
        self.assertEqual(
            eligible_rows(keys, pd.Series([False, True, True])).tolist(), [1]
        )

    def test_partial_match(self):
        scores = exact_scores(["قرار", "عقد"], ["عقد", "تعويض", "عمل"])
        self.assertEqual(scores, (1 / 2, 1 / 3, 0.4))

    def test_course_tfidf_by_hand(self):
        # TF = 2/10, IDF = log10(100/10) = 1; a term in every document scores 0.
        scores = tfidf({"عقد": 2, "المدعي": 4}, 10, {"عقد": 10, "المدعي": 100}, 100)
        self.assertAlmostEqual(scores["عقد"], 0.2)
        self.assertEqual(scores["المدعي"], 0)
        self.assertEqual(top(scores, 1), ["عقد"])

    def test_validation_only_words_stay_out_of_vocabulary(self):
        validation = pd.DataFrame({"الملخص": ["تعويض"], "الموضوعات": ["تعويض"]})
        stats, examples = evaluate(["عقد العمل"], validation)
        self.assertEqual(examples[0]["predicted"], [])
        self.assertEqual(stats["dev_macro_exact_match"]["tfidf"]["5"]["f1"], 0)
        self.assertEqual(stats["dev_gold_candidate_coverage_fraction"], 1)
