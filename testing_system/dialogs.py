"""Диалоговые окна Toplevel: результаты тестирования и просмотр вопроса."""

import tkinter as tk

from .models import Question, TestResult


BG_DIALOG = "#F4F6FB"
BG_CARD = "#FFFFFF"
TEXT_PRIMARY = "#0F172A"
TEXT_SECONDARY = "#475569"
BTN_PRIMARY_BG = "#4F46E5"
BTN_PRIMARY_ACTIVE = "#4338CA"

FONT_TITLE = ("Segoe UI", 14, "bold")
FONT_LABEL = ("Segoe UI", 9, "bold")
FONT_VALUE = ("Segoe UI", 10)
FONT_GRADE = ("Segoe UI", 16, "bold")
FONT_BUTTON = ("Segoe UI", 9, "bold")

GRADE_COLORS: dict[int, tuple[str, str]] = {
    5: ("#DCFCE7", "#166534"),
    4: ("#DBEAFE", "#1E3A8A"),
    3: ("#FEF3C7", "#92400E"),
    2: ("#FEE2E2", "#991B1B"),
}


def center_toplevel(dialog: tk.Toplevel, parent: tk.Misc, width: int, height: int) -> None:
    """Центрирует диалоговое окно относительно главного окна."""
    dialog.update_idletasks()
    px = parent.winfo_rootx()
    py = parent.winfo_rooty()
    pw = parent.winfo_width()
    ph = parent.winfo_height()
    x = max(0, px + (pw - width) // 2)
    y = max(0, py + (ph - height) // 2)
    dialog.geometry(f"{width}x{height}+{x}+{y}")


class TestResultDialog(tk.Toplevel):
    """Отдельное окно Toplevel с подробными результатами тестирования студента."""

    def __init__(self, parent: tk.Tk, result: TestResult) -> None:
        super().__init__(parent)
        self.title("Результат тестирования")
        self.configure(bg=BG_DIALOG)
        self.resizable(False, False)
        self.transient(parent)

        footer = tk.Frame(self, bg=BG_DIALOG)
        footer.pack(side="bottom", fill="x", padx=18, pady=(0, 14))
        tk.Button(
            footer,
            text="Закрыть",
            command=self.destroy,
            font=FONT_BUTTON,
            bg=BTN_PRIMARY_BG,
            fg="#FFFFFF",
            activebackground=BTN_PRIMARY_ACTIVE,
            activeforeground="#FFFFFF",
            relief="flat",
            padx=20,
            pady=6,
            cursor="hand2",
        ).pack(side="right")

        header = tk.Frame(self, bg=BG_DIALOG)
        header.pack(fill="x", padx=18, pady=(14, 8))
        tk.Label(
            header,
            text="Итоги тестирования",
            font=FONT_TITLE,
            bg=BG_DIALOG,
            fg=TEXT_PRIMARY,
        ).pack(side="left")

        g_bg, g_fg = GRADE_COLORS.get(result.grade, ("#E2E8F0", "#0F172A"))
        tk.Label(
            header,
            text=f"  Оценка: {result.grade}  ",
            font=FONT_GRADE,
            bg=g_bg,
            fg=g_fg,
            relief="solid",
            bd=1,
            pady=2,
        ).pack(side="right")

        if result.timed_out:
            tk.Label(
                self,
                text="Время тестирования истекло — тест завершён автоматически.",
                font=FONT_LABEL,
                bg="#FEF3C7",
                fg="#92400E",
                padx=10,
                pady=5,
                relief="solid",
                bd=1,
            ).pack(fill="x", padx=18, pady=(0, 8))

        card = tk.Frame(self, bg=BG_CARD, relief="groove", bd=1, padx=16, pady=12)
        card.pack(fill="both", expand=True, padx=18, pady=(0, 10))
        card.columnconfigure(1, weight=1)

        rows = (
            ("Ф.И.О. студента:", result.student_name),
            ("Группа:", result.group_name),
            ("Дисциплина:", result.discipline),
            ("Дата тестирования:", result.test_date),
            ("Правильные ответы:", f"{result.correct_count} из {result.total_questions}"),
            ("Неправильные / без ответа:", str(result.wrong_count)),
            ("Набранные баллы:", f"{result.earned_points} из {result.max_points}"),
            ("Процент выполнения:", f"{result.percentage:.1f}%"),
            ("Итоговая оценка:", str(result.grade)),
        )

        for idx, (lbl, val) in enumerate(rows):
            tk.Label(
                card,
                text=lbl,
                font=FONT_LABEL,
                bg=BG_CARD,
                fg=TEXT_SECONDARY,
                anchor="w",
            ).grid(row=idx, column=0, sticky="w", padx=(0, 14), pady=4)
            tk.Label(
                card,
                text=val,
                font=("Segoe UI", 10, "bold") if idx >= 7 else FONT_VALUE,
                bg=BG_CARD,
                fg=g_fg if idx == 8 else TEXT_PRIMARY,
                anchor="w",
                wraplength=290,
                justify="left",
            ).grid(row=idx, column=1, sticky="w", pady=4)

        height = 490 if result.timed_out else 450
        center_toplevel(self, parent, 530, height)
        self.grab_set()


class QuestionPreviewDialog(tk.Toplevel):
    """Окно Toplevel для просмотра вопроса преподавателем со всеми вариантами."""

    def __init__(self, parent: tk.Tk, question: Question) -> None:
        super().__init__(parent)
        self.title(f"Просмотр вопроса №{question.question_id}")
        self.configure(bg=BG_DIALOG)
        self.resizable(False, False)
        self.transient(parent)

        footer = tk.Frame(self, bg=BG_DIALOG)
        footer.pack(side="bottom", fill="x", padx=16, pady=(0, 14))
        tk.Button(
            footer,
            text="Закрыть",
            command=self.destroy,
            font=FONT_BUTTON,
            bg=BTN_PRIMARY_BG,
            fg="#FFFFFF",
            activebackground=BTN_PRIMARY_ACTIVE,
            activeforeground="#FFFFFF",
            relief="flat",
            padx=18,
            pady=6,
            cursor="hand2",
        ).pack(side="right")

        header = tk.Frame(self, bg=BG_DIALOG)
        header.pack(fill="x", padx=16, pady=(12, 8))
        tk.Label(
            header,
            text=f"Вопрос №{question.question_id} · {question.discipline}",
            font=FONT_TITLE,
            bg=BG_DIALOG,
            fg=TEXT_PRIMARY,
        ).pack(side="left")
        tk.Label(
            header,
            text=f" Баллов: {question.points} ",
            font=FONT_LABEL,
            bg="#E0E7FF",
            fg="#3730A3",
            relief="solid",
            bd=1,
        ).pack(side="right")

        card = tk.Frame(self, bg=BG_CARD, relief="groove", bd=1, padx=14, pady=12)
        card.pack(fill="both", expand=True, padx=16, pady=(0, 10))

        tk.Label(
            card,
            text=question.text,
            font=("Segoe UI", 11, "bold"),
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            wraplength=500,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(0, 12))

        for idx, option_text in enumerate(question.options):
            is_correct = idx == question.correct_index
            bg = "#DCFCE7" if is_correct else "#F8FAFC"
            fg = "#166534" if is_correct else TEXT_PRIMARY
            marker = "✓ (правильный)" if is_correct else ""
            tk.Label(
                card,
                text=f"{idx + 1}. {option_text}  {marker}",
                font=FONT_LABEL if is_correct else FONT_VALUE,
                bg=bg,
                fg=fg,
                anchor="w",
                padx=10,
                pady=6,
                relief="solid",
                bd=1,
                wraplength=490,
                justify="left",
            ).pack(fill="x", pady=3)

        center_toplevel(self, parent, 590, 400)
        self.grab_set()
