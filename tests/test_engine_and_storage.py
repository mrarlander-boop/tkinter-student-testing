"""Модульные тесты движка тестирования, шкалы оценок, поиска/сортировки и CSV."""

from pathlib import Path
import tempfile
import unittest

from testing_system.engine import (
    ValidationError,
    evaluate_test,
    filter_and_sort_results,
    validate_question_data,
    validate_student_registration,
)
from testing_system.models import Question, TestResult, calculate_grade
from testing_system.storage import (
    StorageError,
    load_questions_from_csv,
    load_results_from_csv,
    save_questions_to_csv,
    save_results_to_csv,
)


class TestEngineAndStorage(unittest.TestCase):
    """Проверка расчёта оценок, валидации, фильтрации, сортировки и CSV-файлов."""

    def test_grading_boundaries(self) -> None:
        self.assertEqual(calculate_grade(100.0), 5)
        self.assertEqual(calculate_grade(90.0), 5)
        self.assertEqual(calculate_grade(89.9), 4)
        self.assertEqual(calculate_grade(75.0), 4)
        self.assertEqual(calculate_grade(74.9), 3)
        self.assertEqual(calculate_grade(50.0), 3)
        self.assertEqual(calculate_grade(49.9), 2)
        self.assertEqual(calculate_grade(0.0), 2)

    def test_registration_and_question_validation(self) -> None:
        valid = validate_student_registration(
            "Иванов Иван", "ПО-324", "Базы данных", "03.12.2026"
        )
        self.assertEqual(valid["student_name"], "Иванов Иван")

        # Пустые поля и неверная дата
        with self.assertRaises(ValidationError):
            validate_student_registration("", "ПО-324", "Базы данных", "03.12.2026")
        with self.assertRaises(ValidationError):
            validate_student_registration("Иванов", "", "Базы данных", "03.12.2026")
        with self.assertRaises(ValidationError):
            validate_student_registration("Иванов", "ПО-324", "Базы данных", "2026-12-03")

        # Валидация вопроса
        with self.assertRaises(ValidationError):
            validate_question_data("Python", "", ("a", "b", "c", "d"), 0, "2")
        with self.assertRaises(ValidationError):
            validate_question_data("Python", "Вопрос?", ("a", "", "c", "d"), 0, "2")
        with self.assertRaises(ValidationError):
            validate_question_data("Python", "Вопрос?", ("a", "b", "c", "d"), 0, "-1")
        with self.assertRaises(ValidationError):
            validate_question_data("Python", "Вопрос?", ("a", "b", "c", "d"), 0, "abc")

    def test_evaluate_test_and_filter_sort_results(self) -> None:
        qs = [
            Question(1, "Python", "Q1", ("a", "b", "c", "d"), 0, 2),
            Question(2, "Python", "Q2", ("a", "b", "c", "d"), 1, 2),
            Question(3, "Python", "Q3", ("a", "b", "c", "d"), 2, 2),
            Question(4, "Python", "Q4", ("a", "b", "c", "d"), 3, 2),
        ]
        # 3 из 4 правильных -> 6 / 8 = 75.0% -> оценка 4
        res = evaluate_test(
            result_id=1,
            student_name="Петров Пётр",
            group_name="ИС-21",
            discipline="Python",
            test_date="03.12.2026",
            questions=qs,
            selected_answers={0: 0, 1: 1, 2: 2, 3: 0},
        )
        self.assertEqual(res.correct_count, 3)
        self.assertEqual(res.wrong_count, 1)
        self.assertEqual(res.earned_points, 6)
        self.assertEqual(res.percentage, 75.0)
        self.assertEqual(res.grade, 4)

        items = [
            res,
            TestResult(2, "Алиева Асем", "ПО-324", "Базы данных", 3, 0, 3, 6, 6, 100.0, 5, "01.12.2026"),
            TestResult(3, "Сидоров Олег", "ПО-324", "Python", 1, 3, 4, 2, 8, 25.0, 2, "05.12.2026"),
        ]
        self.assertEqual(len(filter_and_sort_results(items, name_query="асем")), 1)
        self.assertEqual(len(filter_and_sort_results(items, group_query="по-324")), 2)
        self.assertEqual(len(filter_and_sort_results(items, discipline_filter="Python")), 2)
        self.assertEqual(len(filter_and_sort_results(items, grade_filter="5")), 1)

        by_pct = filter_and_sort_results(items, sort_option="Процент (по убыванию)")
        self.assertEqual([r.result_id for r in by_pct], [2, 1, 3])

        by_date = filter_and_sort_results(items, sort_option="Дата (сначала новые)")
        self.assertEqual([r.result_id for r in by_date], [3, 1, 2])

    def test_missing_files_roundtrip_and_corrupted_csv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            q_file = Path(tmp) / "questions.csv"
            r_file = Path(tmp) / "results.csv"

            # Отсутствие файлов обрабатывается корректно
            default_qs = load_questions_from_csv(q_file)
            self.assertGreaterEqual(len(default_qs), 10)
            self.assertTrue(q_file.exists())
            self.assertEqual(load_results_from_csv(r_file), [])

            # Сохранение и восстановление
            save_questions_to_csv(q_file, default_qs)
            self.assertEqual(len(load_questions_from_csv(q_file)), len(default_qs))

            sample_res = [
                TestResult(1, "Тест Студент", "ПО-1", "Базы данных", 3, 0, 3, 6, 6, 100.0, 5, "03.12.2026", True)
            ]
            save_results_to_csv(r_file, sample_res)
            loaded_res = load_results_from_csv(r_file)
            self.assertEqual(len(loaded_res), 1)
            self.assertTrue(loaded_res[0].timed_out)

            # Повреждённый CSV вызывает StorageError
            broken = Path(tmp) / "broken_q.csv"
            broken.write_text("question_id;discipline;text;option_1;option_2;option_3;option_4;correct_index;points\n1;Python;Q;a;b;c;d;99;2\n", encoding="utf-8")
            with self.assertRaises(StorageError):
                load_questions_from_csv(broken)


if __name__ == "__main__":
    unittest.main()
