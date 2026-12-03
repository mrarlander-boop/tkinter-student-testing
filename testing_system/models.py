"""Модели данных, роли пользователей, шкала оценок и стартовый банк вопросов."""

from dataclasses import dataclass


DATE_FORMAT = "%d.%m.%Y"

ROLE_STUDENT = "Студент"
ROLE_TEACHER = "Преподаватель"
ROLES: tuple[str, ...] = (ROLE_STUDENT, ROLE_TEACHER)

DEFAULT_TEACHER_PASSWORD = "teacher123"
DEFAULT_TEST_MINUTES = 5

DEFAULT_DISCIPLINES: tuple[str, ...] = (
    "Программирование на Python",
    "Базы данных",
    "Веб-технологии",
)

SORT_OPTIONS: tuple[str, ...] = (
    "По умолчанию",
    "Процент (по убыванию)",
    "Процент (по возрастанию)",
    "Дата (сначала новые)",
    "Дата (сначала старые)",
)


def calculate_grade(percentage: float) -> int:
    """Выставляет оценку по шкале: 90–100% -> 5, 75–89% -> 4, 50–74% -> 3, <50% -> 2."""
    if percentage >= 90.0:
        return 5
    if percentage >= 75.0:
        return 4
    if percentage >= 50.0:
        return 3
    return 2


@dataclass
class Question:
    """Представляет один вопрос из банка тестирования."""

    question_id: int
    discipline: str
    text: str
    options: tuple[str, str, str, str]
    correct_index: int  # 0..3
    points: int = 1

    @property
    def correct_text(self) -> str:
        return self.options[self.correct_index]

    def to_bank_row(self) -> tuple[int, str, str, str, int]:
        """Возвращает значения столбцов для таблицы банка вопросов."""
        short_text = self.text if len(self.text) <= 70 else self.text[:67] + "..."
        return (
            self.question_id,
            self.discipline,
            short_text,
            f"{self.correct_index + 1}) {self.correct_text}",
            self.points,
        )


@dataclass
class TestResult:
    """Представляет сохранённый результат прохождения теста студентом."""

    result_id: int
    student_name: str
    group_name: str
    discipline: str
    correct_count: int
    wrong_count: int
    total_questions: int
    earned_points: int
    max_points: int
    percentage: float
    grade: int
    test_date: str
    timed_out: bool = False

    def to_table_row(self) -> tuple[str, str, str, str, str, int, str]:
        """Возвращает 7 столбцов для таблицы результатов Treeview."""
        return (
            self.student_name,
            self.group_name,
            self.discipline,
            f"{self.correct_count} / {self.total_questions}",
            f"{self.percentage:.1f}%",
            self.grade,
            self.test_date,
        )


def create_default_question_bank() -> list[Question]:
    """Создаёт начальный банк из 12 вопросов по трём дисциплинам."""
    return [
        # Программирование на Python (6 вопросов)
        Question(
            1,
            "Программирование на Python",
            "Какой тип данных в Python является неизменяемым (immutable)?",
            ("list (список)", "dict (словарь)", "tuple (кортеж)", "set (множество)"),
            2,
            2,
        ),
        Question(
            2,
            "Программирование на Python",
            "Какой блок используется в Python для перехвата исключений?",
            ("catch", "except", "rescue", "handle"),
            1,
            2,
        ),
        Question(
            3,
            "Программирование на Python",
            "Какой виджет Tkinter предназначен для отображения табличных данных?",
            ("Listbox", "Canvas", "ttk.Treeview", "Spinbox"),
            2,
            2,
        ),
        Question(
            4,
            "Программирование на Python",
            "Что вернёт выражение len('Python')?",
            ("5", "6", "7", "Ошибку TypeError"),
            1,
            1,
        ),
        Question(
            5,
            "Программирование на Python",
            "Какое ключевое слово определяет функцию в Python?",
            ("func", "function", "def", "lambda_def"),
            2,
            1,
        ),
        Question(
            6,
            "Программирование на Python",
            "Какой метод запускает главный цикл обработки событий в Tkinter?",
            ("root.start()", "root.mainloop()", "root.run()", "root.exec()"),
            1,
            2,
        ),
        # Базы данных (3 вопроса)
        Question(
            7,
            "Базы данных",
            "Какая команда SQL используется для выборки данных из таблицы?",
            ("GET", "SELECT", "EXTRACT", "FETCH_ALL"),
            1,
            2,
        ),
        Question(
            8,
            "Базы данных",
            "Для чего предназначен первичный ключ (PRIMARY KEY) в таблице?",
            (
                "Для сортировки строк по алфавиту",
                "Для уникальной идентификации каждой записи",
                "Для шифрования столбца",
                "Для ускорения удаления таблицы",
            ),
            1,
            2,
        ),
        Question(
            9,
            "Базы данных",
            "Какой оператор SQL фильтрует строки по условию?",
            ("WHERE", "ORDER BY", "GROUP", "LIMIT"),
            0,
            2,
        ),
        # Веб-технологии (3 вопроса)
        Question(
            10,
            "Веб-технологии",
            "Какой HTML-тег используется для создания гиперссылки?",
            ("<link>", "<a>", "<href>", "<url>"),
            1,
            2,
        ),
        Question(
            11,
            "Веб-технологии",
            "Какое CSS-свойство задаёт цвет текста элемента?",
            ("font-color", "text-style", "color", "foreground"),
            2,
            2,
        ),
        Question(
            12,
            "Веб-технологии",
            "Какой HTTP-код означает успешный ответ сервера?",
            ("200", "301", "404", "500"),
            0,
            2,
        ),
    ]
