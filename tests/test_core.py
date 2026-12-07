import unittest
from unittest.mock import patch

from zxcvbn import zxcvbn

from password_security_checker.core import (
    ALPHABET,
    CHARACTER_GROUPS,
    MAX_CHECK_LENGTH,
    SUGGESTION_LENGTH,
    assess_password,
    generate_password,
)


class PasswordAssessmentTests(unittest.TestCase):
    def test_empty_and_over_limit_inputs_skip_estimation(self):
        with patch("password_security_checker.core.zxcvbn") as estimator:
            self.assertIsNone(assess_password("").score)
            too_long = assess_password("a" * (MAX_CHECK_LENGTH + 1))
            self.assertIsNone(too_long.score)
            self.assertIn(str(MAX_CHECK_LENGTH), too_long.advice)
        estimator.assert_not_called()

    def test_weak_patterns_have_low_scores(self):
        for password in ("password123!", "qwertyuiop", "abcabcabcabcabc", " " * 40):
            with self.subTest(password=password):
                self.assertLessEqual(assess_password(password).score, 1)

    def test_short_passwords_cannot_get_a_strong_label(self):
        for password in ("Aa1!1111", "1r$B-x9Q!"):
            with self.subTest(password=password):
                self.assertLessEqual(assess_password(password).score, 2)

    def test_stronger_passphrase_with_spaces_gets_a_score(self):
        self.assertGreaterEqual(assess_password("cobalt veranda tulip igloo").score, 3)

    def test_unicode_and_surrounding_spaces_are_passed_through(self):
        password = "  café شکوفه 🌷 "
        with patch("password_security_checker.core.zxcvbn", wraps=zxcvbn) as estimator:
            assessment = assess_password(password)
        estimator.assert_called_once_with(password, max_length=MAX_CHECK_LENGTH)
        self.assertIn(assessment.score, range(5))
        self.assertNotIn(password, assessment.advice)

    def test_limit_and_control_characters(self):
        self.assertIn(assess_password("é" * MAX_CHECK_LENGTH).score, range(5))
        for password in ("abc\ndef", "abc\x00def", "abc\tdef", "abc\ud800def", "abc\u2028def"):
            with self.subTest(password=password):
                self.assertIsNone(assess_password(password).score)

    def test_short_input_gets_length_advice(self):
        self.assertIn("15 characters", assess_password("short").advice)

    def test_invisible_marks_and_look_alikes_do_not_hide_common_passwords(self):
        for password in (
            "\u200b".join("password123!"),
            "\ufe0f".join("password123!"),
            "\u034f".join("password123!"),
            "Ｐａｓｓｗｏｒｄ１２３！",
        ):
            with self.subTest(password=password):
                self.assertLessEqual(assess_password(password).score, 1)

    def test_all_invisible_or_expanded_input_gets_actionable_feedback(self):
        self.assertEqual(assess_password("\u200b\u034f\ufe0f" * 6).score, 0)
        with patch("password_security_checker.core.zxcvbn") as estimator:
            # Each ligature expands to three letters during the comparison.
            assessment = assess_password("\ufb03" * 40)
        estimator.assert_not_called()
        self.assertIsNone(assessment.score)
        self.assertIn("expands", assessment.advice)

    def test_common_persian_words_and_spelling_variants_are_weak(self):
        for password in (
            "گذرواژه۱۲۳!", "رمز\u200cعبور١٢٣!", "كَلِمِه\u200cعبور۱۲۳", "ســــلام۱۲۳",
            "على۱۲۳", "دوستتدارم۱۴۰۳!", "تهران۱۲۳۴", "سلامدوستتدارمتهرانایران", "سلام دوستتدارم تهران ایران",
        ):
            with self.subTest(password=password):
                result = assess_password(password)
                self.assertLessEqual(result.score, 2)
                self.assertIn("Common words", result.advice)

    def test_simple_persian_keyboard_walks_are_weak(self):
        for password in (
            "ضصثقفغعهخحجچ۱۲۳۴!", "شسیبلاتنمکگ۱۲۳۴!", "ظطزرذدپو۱۲۳۴!",
            "چجحخهعغفقثصض٢٠٢٦!", "۱ضشظ۲صسط۳ثیز۴قبر!", "ضصثقفغ\u200cشسیبلاتنمك۱۴۰۵!",
        ):
            with self.subTest(password=password):
                result = assess_password(password)
                self.assertLessEqual(result.score, 2)
                self.assertIn("Persian keyboard", result.advice)

    def test_dates_and_long_digit_runs_do_not_hide_simple_patterns(self):
        row = "ضصثقفغعهخحجچ"
        word_chain = "سلامدوستتدارمتهرانایران"
        for password, advice in (
            (row + "۱۴۰۵۰۱۰۱!", "Persian keyboard"),
            ("١٤٠٥-٠١-٠١!" + row, "Persian keyboard"),
            (row + "۱۴۰۵/۱/۱!", "Persian keyboard"),
            (row + "۱۲۳۴۵۶۷۸۹۰!", "Persian keyboard"),
            (row + "۹۸۷۶۵۴۳۲!", "Persian keyboard"),
            (word_chain + "۱۴۰۵۰۱۰۱!", "Common words"),
            ("۱/۱/۲۶!" + word_chain, "Common words"),
            (word_chain + "۷۷۷۷۷۷۷۷!", "Common words"),
        ):
            with self.subTest(password=password):
                result = assess_password(password)
                self.assertLessEqual(result.score, 2)
                self.assertIn(advice, result.advice)

    def test_unrelated_digits_are_not_treated_as_a_date_or_run(self):
        result = assess_password("ضصثقفغعهخحجچ" + "۰۹۳۶۸۴۲۵۱۷!")
        self.assertGreaterEqual(result.score, 3)
        self.assertNotIn("Persian keyboard", result.advice)

    def test_common_words_in_other_scripts_are_weak(self):
        for password in (
            "كَلِمَةالسر١٢٣", "پاکستان۱۲۳۴", "contraseña2026", "motdepasse123", "kennwort123",
            "пароль1234", "merhaba1234", "palavrapasse123", "पासवर्ड१२३", "生日快乐123",
            "パスワード123", "비밀번호123",
        ):
            with self.subTest(password=password):
                self.assertLessEqual(assess_password(password).score, 2)

    def test_uncommon_multilingual_text_can_still_score_high(self):
        for password in ("کاشی کبالت توت‌فرنگی شبدر", "veranda igloo 桔梗 کبالت", "ضصثقفغ--کبالت شبدر توت"):
            with self.subTest(password=password):
                self.assertGreaterEqual(assess_password(password).score, 3)


class PasswordGenerationTests(unittest.TestCase):
    def test_generated_passwords_include_all_groups(self):
        for _ in range(20):
            password = generate_password()
            self.assertEqual(len(password), SUGGESTION_LENGTH)
            self.assertTrue(set(password) <= set(ALPHABET))
            for group in CHARACTER_GROUPS:
                self.assertTrue(set(password).intersection(group))

    def test_generator_retries_instead_of_patching_character_positions(self):
        accepted = "aA1!" * (SUGGESTION_LENGTH // 4)
        samples = "a" * SUGGESTION_LENGTH + accepted
        with patch("password_security_checker.core.secrets.choice", side_effect=samples) as draw:
            self.assertEqual(generate_password(), accepted)
        self.assertEqual(draw.call_count, 2 * SUGGESTION_LENGTH)
