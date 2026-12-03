"""Интеграционные тесты Tkinter-приложения «Система тестирования студентов» (Задание 20)."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from testing_system.app import MIN_HEIGHT, MIN_WIDTH, WINDOW_TITLE, create_app
from testing_system.models import (
    DEFAULT_TEACHER_PASSWORD,
    ROLE_STUDENT,
    ROLE_TEACHER,
)


class TestStudentTestingApp(unittest.TestCase):
    """Тесты ролей, прохождения теста, таймера, прогресс-бара, банка вопросов и перезапуска."""

    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.q_file = Path(self.tmp_dir.name) / "questions.csv"
        self.r_file = Path(self.tmp_dir.name) / "results.csv"
        self.root, self.app = create_app(
            questions_file=self.q_file,
            results_file=self.r_file,
        )
        self.root.withdraw()
        self.root.update_idletasks()

    def tearDown(self) -> None:
        self.app._stop_timer()
        if self.root.winfo_exists():
            self.root.destroy()
        self.tmp_dir.cleanup()

    def test_window_size_title_and_role_restrictions(self) -> None:
        self.assertEqual(self.root.title(), WINDOW_TITLE)
        self.assertGreaterEqual(MIN_WIDTH, 900)
        self.assertGreaterEqual(MIN_HEIGHT, 650)

        # Студент не видит вкладку «Банк вопросов» и не может редактировать вопросы
        self.app.auth_role_var.set(ROLE_STUDENT)
        self.assertTrue(self.app.login())
        tab_texts = [self.app.notebook.tab(t, "text").strip() for t in self.app.notebook.tabs()]
        self.assertNotIn("Банк вопросов", tab_texts)

        with patch("testing_system.app.messagebox.showerror") as mock_err:
            self.assertFalse(self.app.save_question_form())
            mock_err.assert_called_once()

        # Неверный пароль преподавателя отклоняется
        self.app.show_auth_screen()
        self.app.auth_role_var.set(ROLE_TEACHER)
        self.app.auth_password_var.set("wrong_pass")
        with patch("testing_system.app.messagebox.showerror") as mock_err:
            self.assertFalse(self.app.login())
            mock_err.assert_called_once()

        # Верный пароль преподавателя открывает «Банк вопросов»
        self.app.auth_password_var.set(DEFAULT_TEACHER_PASSWORD)
        self.assertTrue(self.app.login())
        tab_texts_t = [self.app.notebook.tab(t, "text").strip() for t in self.app.notebook.tabs()]
        self.assertIn("Банк вопросов", tab_texts_t)

    @patch("testing_system.app.messagebox.showinfo")
    @patch("testing_system.app.messagebox.askyesno", return_value=True)
    def test_teacher_question_crud_and_preview(self, mock_confirm, mock_info) -> None:
        self.app.auth_role_var.set(ROLE_TEACHER)
        self.app.auth_password_var.set(DEFAULT_TEACHER_PASSWORD)
        self.app.login()

        initial_count = len(self.app.questions)
        self.app.q_discipline_var.set("Базы данных")
        self.app.q_text_box.insert("1.0", "Какая команда удаляет таблицу в SQL?")
        for i, val in enumerate(("REMOVE", "DROP TABLE", "CLEAR", "ERASE")):
            self.app.q_option_vars[i].set(val)
        self.app.q_correct_var.set(1)
        self.app.q_points_var.set("3")

        self.assertTrue(self.app.save_question_form())
        self.assertEqual(len(self.app.questions), initial_count + 1)
        mock_info.assert_called()

        new_id = str(self.app.questions[-1].question_id)
        self.app.bank_tree.selection_set(new_id)

        preview = self.app.preview_selected_question()
        self.assertIsNotNone(preview)
        preview.destroy()

        self.assertTrue(self.app.edit_selected_question())
        self.app.q_points_var.set("4")
        self.assertTrue(self.app.save_question_form())
        self.assertEqual(self.app.questions[-1].points, 4)

        self.app.bank_tree.selection_set(new_id)
        self.assertTrue(self.app.delete_selected_question())
        mock_confirm.assert_called_once()
        self.assertEqual(len(self.app.questions), initial_count)

    @patch("testing_system.app.messagebox.showerror")
    def test_empty_registration_fields_blocked(self, mock_error) -> None:
        self.app.auth_role_var.set(ROLE_STUDENT)
        self.app.login()
        self.assertFalse(self.app.start_test())
        mock_error.assert_called_once()

    def test_navigation_saved_answers_progressbar_unanswered_prompt_and_timeout(self) -> None:
        self.app.auth_role_var.set(ROLE_STUDENT)
        self.app.login()

        self.app.student_name_var.set("Нурланов Арман")
        self.app.group_name_var.set("ПО-324")
        self.app.discipline_var.set("Базы данных")  # 3 вопроса
        self.app.test_date_var.set("03.12.2026")

        self.assertTrue(self.app.start_test(duration_seconds=2))
        self.assertEqual(float(self.app.progress_bar["value"]), 1.0)

        # Выбираем правильный ответ на 1-й вопрос и идём дальше
        q0_correct = self.app.session_questions[0].correct_index
        self.app.current_answer_var.set(q0_correct)
        self.app.next_question()
        self.assertEqual(self.app.current_q_index, 1)
        self.assertEqual(float(self.app.progress_bar["value"]), 2.0)

        # Возвращаемся назад — ранее выбранный ответ сохранён!
        self.app.prev_question()
        self.assertEqual(self.app.current_q_index, 0)
        self.assertEqual(self.app.current_answer_var.get(), q0_correct)

        # Попытка завершить с неотвеченными вопросами спрашивает подтверждение
        with patch("testing_system.app.messagebox.askyesno", return_value=False) as mock_ask:
            self.assertFalse(self.app.request_finish_test())
            mock_ask.assert_called_once()
            self.assertTrue(self.app.test_active)

        # Имитируем истечение таймера -> автозавершение, запись результата и окно Toplevel
        self.app.remaining_seconds = 1
        with patch("testing_system.app.messagebox.showwarning") as mock_warn:
            self.app._on_timer_tick()
            mock_warn.assert_called_once()
        self.assertFalse(self.app.test_active)
        self.assertEqual(len(self.app.results), 1)
        self.assertTrue(self.app.results[0].timed_out)

        # Закрываем автоматически открывшийся TestResultDialog
        for child in list(self.root.winfo_children()):
            if child.winfo_class() == "Toplevel":
                child.destroy()

        # Проверка поиска и сброса в таблице результатов
        self.app.search_name_var.set("нурланов")
        self.assertEqual(len(self.app.results_tree.get_children()), 1)
        self.app.search_group_var.set("НЕСУЩ")
        self.assertEqual(len(self.app.results_tree.get_children()), 0)
        self.app.reset_results_filters()
        self.assertEqual(len(self.app.results_tree.get_children()), 1)

        # Повторный запуск восстанавливает вопросы и результаты из CSV
        root2, app2 = create_app(questions_file=self.q_file, results_file=self.r_file)
        root2.withdraw()
        try:
            self.assertEqual(len(app2.results), 1)
            self.assertEqual(app2.results[0].student_name, "Нурланов Арман")
            self.assertGreaterEqual(len(app2.questions), 12)
        finally:
            app2._stop_timer()
            root2.destroy()


if __name__ == "__main__":
    unittest.main()
