"""Tests for diffar. Run: python3 -m unittest -v test_diffar"""
import unittest

import diffar


class TestFold(unittest.TestCase):
    def test_alef_forms_fold(self):
        self.assertEqual(diffar.fold("أحمد"), diffar.fold("احمد"))
        self.assertEqual(diffar.fold("إسلام"), diffar.fold("اسلام"))
        self.assertEqual(diffar.fold("آمن"), diffar.fold("امن"))

    def test_teh_marbuta_folds(self):
        self.assertEqual(diffar.fold("مدرسة"), diffar.fold("مدرسه"))

    def test_alef_maqsura_folds(self):
        self.assertEqual(diffar.fold("هدى"), diffar.fold("هدي"))

    def test_diacritics_and_tatweel_removed(self):
        self.assertEqual(diffar.fold("كَتَبَ"), diffar.fold("كتب"))
        self.assertEqual(diffar.fold("كـــتب"), diffar.fold("كتب"))

    def test_latin_case_folds(self):
        self.assertEqual(diffar.fold("Python"), diffar.fold("python"))

    def test_digits_are_kept(self):
        self.assertNotEqual(diffar.fold("٢٠٢٦"), diffar.fold("٢٠٢٥"))

    def test_folding_is_lossy_on_known_pairs(self):
        # على (on) and علي (Ali) fold together: the reason variants are shown.
        self.assertEqual(diffar.fold("على"), diffar.fold("علي"))


class TestTokenize(unittest.TestCase):
    def test_words_and_punctuation_split(self):
        self.assertEqual(diffar.tokenize("قال: نعم."), ["قال", ":", "نعم", "."])

    def test_arabic_comma_and_question_mark(self):
        self.assertEqual(diffar.tokenize("لماذا؟ لا،"), ["لماذا", "؟", "لا", "،"])

    def test_diacritic_stays_inside_word(self):
        self.assertEqual(diffar.tokenize("جميلاً."), ["جميلاً", "."])

    def test_whitespace_dropped(self):
        self.assertEqual(diffar.tokenize("  أ  ب \n ج "), ["أ", "ب", "ج"])


class TestDiff(unittest.TestCase):
    def test_identical_text_is_all_same(self):
        ops = diffar.diff("نص واحد", "نص واحد")
        self.assertEqual(diffar.summarize(ops)["same"], 2)
        self.assertEqual(diffar.summarize(ops)["real"], 0)

    def test_spelling_only_change_is_variant(self):
        ops = diffar.diff("ذهبت إلى المدرسة", "ذهبت الي المدرسه")
        counts = diffar.summarize(ops)
        self.assertEqual(counts["variant"], 2)
        self.assertEqual(counts["real"], 0)

    def test_replaced_word_is_real_edit(self):
        ops = diffar.diff("الجو جميل", "الجو بارد")
        counts = diffar.summarize(ops)
        self.assertEqual(counts["replace"], 1)
        self.assertEqual(counts["variant"], 0)

    def test_insert_and_delete(self):
        ops = diffar.diff("كتاب جديد", "كتاب")
        counts = diffar.summarize(ops)
        self.assertEqual(counts["delete"], 1)
        self.assertEqual(diffar.summarize(diffar.diff("كتاب", "كتاب جديد"))["insert"], 1)

    def test_changed_tokens_counts_both_sides_of_replace(self):
        ops = diffar.diff("الجو جميل", "الجو بارد")
        self.assertEqual(diffar.changed_tokens(ops), 2)

    def test_report_counts_line(self):
        text, _ops, counts = diffar.report("أ ب ج", "أ ب د")
        self.assertIn("real edits 1", text)
        self.assertEqual(counts["real"], 1)


if __name__ == "__main__":
    unittest.main()
