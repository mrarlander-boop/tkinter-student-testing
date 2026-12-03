"""Главное окно приложения «Система тестирования студентов» на Tkinter."""

from datetime import date
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from .dialogs import QuestionPreviewDialog, TestResultDialog
from .engine import (
    ValidationError,
    evaluate_test,
    filter_and_sort_results,
    next_question_id,
    next_result_id,
    validate_question_data,
    validate_student_registration,
)
from .models import (
    DATE_FORMAT,
    DEFAULT_DISCIPLINES,
    DEFAULT_TEACHER_PASSWORD,
    DEFAULT_TEST_MINUTES,
    ROLE_STUDENT,
    ROLE_TEACHER,
    SORT_OPTIONS,
    Question,
    TestResult,
)
from .storage import (
    DEFAULT_QUESTIONS_FILE,
    DEFAULT_RESULTS_FILE,
    StorageError,
    load_questions_from_csv,
    load_results_from_csv,
    save_questions_to_csv,
    save_results_to_csv,
)


WINDOW_TITLE = "Система тестирования студентов"
WINDOW_WIDTH = 1180
WINDOW_HEIGHT = 760
MIN_WIDTH = 900
MIN_HEIGHT = 650

BG_MAIN = "#F4F6FB"
BG_HEADER = "#1E1B4B"
BG_CARD = "#FFFFFF"
BG_TABLE_HEAD = "#E2E8F0"
BORDER_COLOR = "#CBD5E1"

TEXT_PRIMARY = "#0F172A"
TEXT_SECONDARY = "#475569"

BTN_PRIMARY = "#4F46E5"
BTN_PRIMARY_ACTIVE = "#4338CA"
BTN_SUCCESS = "#0F766E"
BTN_SUCCESS_ACTIVE = "#115E59"
BTN_DANGER = "#DC2626"
BTN_DANGER_ACTIVE = "#B91C1C"
BTN_SECONDARY = "#E2E8F0"
BTN_SECONDARY_ACTIVE = "#CBD5E1"

FONT_TITLE = ("Segoe UI", 14, "bold")
FONT_SECTION = ("Segoe UI", 10, "bold")
FONT_BASE = ("Segoe UI", 9)
FONT_BUTTON = ("Segoe UI", 9, "bold")
FONT_SMALL = ("Segoe UI", 8)
FONT_QUESTION = ("Segoe UI", 12, "bold")
FONT_OPTION = ("Segoe UI", 10)
FONT_TIMER = ("Segoe UI", 11, "bold")


def configure_styles(root: tk.Tk) -> ttk.Style:
    """Настраивает светлую академическую тему виджетов ttk."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure("App.TNotebook", background=BG_MAIN, borderwidth=0)
    style.configure(
        "App.TNotebook.Tab",
        background="#E2E8F0",
        foreground=TEXT_PRIMARY,
        font=FONT_SECTION,
        padding=(14, 6),
    )
    style.map(
        "App.TNotebook.Tab",
        background=[("selected", BG_CARD)],
        foreground=[("selected", BTN_PRIMARY)],
    )

    style.configure(
        "App.TCombobox",
        fieldbackground="#FFFFFF",
        background=BTN_SECONDARY,
        foreground=TEXT_PRIMARY,
        bordercolor=BORDER_COLOR,
        padding=3,
    )
    style.map(
        "App.TCombobox",
        fieldbackground=[("readonly", "#FFFFFF")],
        selectbackground=[("readonly", "#FFFFFF")],
        selectforeground=[("readonly", TEXT_PRIMARY)],
    )

    style.configure(
        "App.Horizontal.TProgressbar",
        troughcolor="#E2E8F0",
        background=BTN_PRIMARY,
        thickness=14,
    )

    style.configure(
        "App.Treeview",
        background=BG_CARD,
        fieldbackground=BG_CARD,
        foreground=TEXT_PRIMARY,
        rowheight=25,
        font=FONT_BASE,
        bordercolor=BORDER_COLOR,
    )
    style.configure(
        "App.Treeview.Heading",
        background=BG_TABLE_HEAD,
        foreground=TEXT_PRIMARY,
        font=FONT_BUTTON,
        relief="flat",
        padding=(6, 5),
    )
    style.map(
        "App.Treeview",
        background=[("selected", "#C7D2FE")],
        foreground=[("selected", TEXT_PRIMARY)],
    )
    return style


def center_window(root: tk.Tk, width: int, height: int) -> None:
    """Устанавливает размер окна и центрирует его на экране."""
    root.update_idletasks()
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    fw = min(width, max(MIN_WIDTH, sw - 40))
    fh = min(height, max(MIN_HEIGHT, sh - 70))
    x = max(0, (sw - fw) // 2)
    y = max(0, (sh - fh) // 2)
    root.geometry(f"{fw}x{fh}+{x}+{y}")


def make_entry(parent: tk.Widget, var: tk.StringVar, **extra) -> tk.Entry:
    """Создаёт стилизованное поле ввода Entry."""
    opts = {
        "textvariable": var,
        "font": FONT_BASE,
        "bg": "#FFFFFF",
        "fg": TEXT_PRIMARY,
        "insertbackground": TEXT_PRIMARY,
        "relief": "solid",
        "bd": 1,
        "highlightthickness": 1,
        "highlightcolor": BTN_PRIMARY,
        "highlightbackground": BORDER_COLOR,
    }
    opts.update(extra)
    return tk.Entry(parent, **opts)


class StudentTestingApp:
    """Главное окно и контроллер приложения «Система тестирования студентов»."""

    def __init__(
        self,
        root: tk.Tk,
        questions_file: str | Path | None = None,
        results_file: str | Path | None = None,
    ) -> None:
        self.root = root
        self.questions_file = (
            Path(questions_file) if questions_file is not None else DEFAULT_QUESTIONS_FILE
        )
        self.results_file = (
            Path(results_file) if results_file is not None else DEFAULT_RESULTS_FILE
        )

        self.questions: list[Question] = []
        self.results: list[TestResult] = []
        self.current_role: str | None = None
        self.editing_question_id: int | None = None

        # Состояние активной сессии тестирования
        self.test_active: bool = False
        self.session_student: dict = {}
        self.session_questions: list[Question] = []
        self.session_answers: dict[int, int] = {}
        self.current_q_index: int = 0
        self.remaining_seconds: int = 0
        self._timer_after_id: str | None = None

        # Переменные авторизации
        self.auth_role_var = tk.StringVar(value=ROLE_STUDENT)
        self.auth_password_var = tk.StringVar()
        self.role_badge_var = tk.StringVar(value="Не авторизован")

        # Переменные регистрации студента и старта теста
        self.student_name_var = tk.StringVar()
        self.group_name_var = tk.StringVar()
        self.discipline_var = tk.StringVar()
        self.test_date_var = tk.StringVar(value=date.today().strftime(DATE_FORMAT))
        self.test_minutes_var = tk.StringVar(value=str(DEFAULT_TEST_MINUTES))
        self.available_questions_var = tk.StringVar(value="Доступно вопросов: 0")

        # Переменные прохождения теста
        self.test_header_info_var = tk.StringVar()
        self.question_counter_var = tk.StringVar(value="Вопрос 0 из 0")
        self.answered_counter_var = tk.StringVar(value="Отвечено: 0 из 0")
        self.timer_var = tk.StringVar(value="Время: 00:00")
        self.question_text_var = tk.StringVar()
        self.question_points_var = tk.StringVar()
        self.current_answer_var = tk.IntVar(value=-1)

        # Переменные редактора вопросов (Преподаватель)
        self.q_discipline_var = tk.StringVar()
        self.q_option_vars = [tk.StringVar() for _ in range(4)]
        self.q_correct_var = tk.IntVar(value=0)
        self.q_points_var = tk.StringVar(value="2")
        self.q_edit_hint_var = tk.StringVar(value="")

        # Переменные поиска, фильтрации и сортировки результатов
        self.search_name_var = tk.StringVar()
        self.search_group_var = tk.StringVar()
        self.filter_discipline_var = tk.StringVar(value="Все дисциплины")
        self.filter_grade_var = tk.StringVar(value="Все оценки")
        self.sort_results_var = tk.StringVar(value=SORT_OPTIONS[0])
        self.results_count_var = tk.StringVar(value="Результатов: 0")

        self._setup_window()
        self._build_layout()
        self._bind_events()
        self.load_data()
        self.show_auth_screen()

    def _setup_window(self) -> None:
        self.root.title(WINDOW_TITLE)
        self.root.configure(bg=BG_MAIN)
        self.root.minsize(MIN_WIDTH, MIN_HEIGHT)
        center_window(self.root, WINDOW_WIDTH, WINDOW_HEIGHT)
        self.style = configure_styles(self.root)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_layout(self) -> None:
        # Верхняя шапка
        top_bar = tk.Frame(self.root, bg=BG_HEADER, padx=16, pady=10)
        top_bar.pack(fill="x")

        tk.Label(
            top_bar,
            text=WINDOW_TITLE,
            font=FONT_TITLE,
            bg=BG_HEADER,
            fg="#FFFFFF",
        ).pack(side="left")

        right_bar = tk.Frame(top_bar, bg=BG_HEADER)
        right_bar.pack(side="right")

        self.role_badge_label = tk.Label(
            right_bar,
            textvariable=self.role_badge_var,
            font=FONT_BUTTON,
            bg="#312E81",
            fg="#E0E7FF",
            padx=10,
            pady=4,
        )
        self.role_badge_label.pack(side="left", padx=(0, 8))

        self.switch_role_button = tk.Button(
            right_bar,
            text="Сменить роль",
            command=self.logout_to_auth,
            font=FONT_BUTTON,
            bg="#4338CA",
            fg="#FFFFFF",
            activebackground="#3730A3",
            activeforeground="#FFFFFF",
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
        )
        self.switch_role_button.pack(side="left")

        # Контейнер экранов (экран авторизации ИЛИ основная рабочая область)
        self.content_container = tk.Frame(self.root, bg=BG_MAIN)
        self.content_container.pack(fill="both", expand=True, padx=14, pady=12)

        self._build_auth_frame(self.content_container)
        self._build_workspace_frame(self.content_container)

    def _build_auth_frame(self, parent: tk.Widget) -> None:
        """Создаёт экран выбора роли и авторизации пользователя."""
        self.auth_frame = tk.Frame(parent, bg=BG_MAIN)

        card = tk.LabelFrame(
            self.auth_frame,
            text=" Авторизация пользователя ",
            font=FONT_SECTION,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            relief="groove",
            bd=1,
            padx=24,
            pady=20,
        )
        card.place(relx=0.5, rely=0.45, anchor="center", width=460)

        tk.Label(
            card,
            text="Выберите режим работы системы:",
            font=("Segoe UI", 11, "bold"),
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", pady=(0, 10))

        role_row = tk.Frame(card, bg=BG_CARD)
        role_row.pack(fill="x", pady=(0, 12))

        tk.Radiobutton(
            role_row,
            text="Студент (прохождение теста и просмотр результатов)",
            variable=self.auth_role_var,
            value=ROLE_STUDENT,
            command=self._update_auth_fields,
            font=FONT_BASE,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            activebackground=BG_CARD,
            selectcolor=BG_CARD,
            cursor="hand2",
            anchor="w",
        ).pack(fill="x", pady=2)

        tk.Radiobutton(
            role_row,
            text="Преподаватель (управление банком вопросов и журнал)",
            variable=self.auth_role_var,
            value=ROLE_TEACHER,
            command=self._update_auth_fields,
            font=FONT_BASE,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            activebackground=BG_CARD,
            selectcolor=BG_CARD,
            cursor="hand2",
            anchor="w",
        ).pack(fill="x", pady=2)

        self.password_container = tk.Frame(card, bg=BG_CARD)
        tk.Label(
            self.password_container,
            text="Пароль преподавателя:",
            font=FONT_BASE,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", pady=(0, 4))
        self.auth_password_entry = make_entry(
            self.password_container, self.auth_password_var, show="•"
        )
        self.auth_password_entry.pack(fill="x", ipady=3)
        tk.Label(
            self.password_container,
            text=f"Пароль по умолчанию: {DEFAULT_TEACHER_PASSWORD}",
            font=FONT_SMALL,
            bg=BG_CARD,
            fg=TEXT_SECONDARY,
            anchor="w",
        ).pack(fill="x", pady=(3, 0))

        self.login_button = tk.Button(
            card,
            text="Войти в систему",
            command=self.login,
            font=FONT_BUTTON,
            bg=BTN_PRIMARY,
            fg="#FFFFFF",
            activebackground=BTN_PRIMARY_ACTIVE,
            activeforeground="#FFFFFF",
            relief="flat",
            padx=20,
            pady=9,
            cursor="hand2",
        )
        self.login_button.pack(fill="x", pady=(16, 0))

    def _build_workspace_frame(self, parent: tk.Widget) -> None:
        """Создаёт основную рабочую область с вкладками."""
        self.workspace_frame = tk.Frame(parent, bg=BG_MAIN)
        self.notebook = ttk.Notebook(self.workspace_frame, style="App.TNotebook")
        self.notebook.pack(fill="both", expand=True)

        self.testing_tab = tk.Frame(self.notebook, bg=BG_MAIN, padx=8, pady=8)
        self.bank_tab = tk.Frame(self.notebook, bg=BG_MAIN, padx=8, pady=8)
        self.results_tab = tk.Frame(self.notebook, bg=BG_MAIN, padx=8, pady=8)

        self._build_testing_tab(self.testing_tab)
        self._build_question_bank_tab(self.bank_tab)
        self._build_results_tab(self.results_tab)

    def _build_testing_tab(self, parent: tk.Widget) -> None:
        """Вкладка «Тестирование»: регистрация студента и прохождение теста."""
        # --- Подэкран А: Регистрация студента перед началом теста ---
        self.start_test_panel = tk.Frame(parent, bg=BG_MAIN)

        reg_card = tk.LabelFrame(
            self.start_test_panel,
            text=" Регистрация студента для прохождения теста ",
            font=FONT_SECTION,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            relief="groove",
            bd=1,
            padx=20,
            pady=16,
        )
        reg_card.place(relx=0.5, rely=0.45, anchor="center", width=560)
        reg_card.columnconfigure(1, weight=1)

        tk.Label(reg_card, text="Ф.И.О.: *", font=FONT_BASE, bg=BG_CARD, fg=TEXT_PRIMARY).grid(
            row=0, column=0, sticky="w", padx=(0, 12), pady=6
        )
        self.student_name_entry = make_entry(reg_card, self.student_name_var)
        self.student_name_entry.grid(row=0, column=1, sticky="ew", pady=6, ipady=2)

        tk.Label(reg_card, text="Группа: *", font=FONT_BASE, bg=BG_CARD, fg=TEXT_PRIMARY).grid(
            row=1, column=0, sticky="w", padx=(0, 12), pady=6
        )
        self.group_name_entry = make_entry(reg_card, self.group_name_var)
        self.group_name_entry.grid(row=1, column=1, sticky="ew", pady=6, ipady=2)

        tk.Label(reg_card, text="Дисциплина: *", font=FONT_BASE, bg=BG_CARD, fg=TEXT_PRIMARY).grid(
            row=2, column=0, sticky="w", padx=(0, 12), pady=6
        )
        self.discipline_combobox = ttk.Combobox(
            reg_card,
            textvariable=self.discipline_var,
            values=DEFAULT_DISCIPLINES,
            state="readonly",
            font=FONT_BASE,
            style="App.TCombobox",
        )
        self.discipline_combobox.grid(row=2, column=1, sticky="ew", pady=6)

        tk.Label(
            reg_card, text="Дата (ДД.ММ.ГГГГ): *", font=FONT_BASE, bg=BG_CARD, fg=TEXT_PRIMARY
        ).grid(row=3, column=0, sticky="w", padx=(0, 12), pady=6)
        date_row = tk.Frame(reg_card, bg=BG_CARD)
        date_row.grid(row=3, column=1, sticky="ew", pady=6)
        date_row.columnconfigure(0, weight=1)
        make_entry(date_row, self.test_date_var).grid(row=0, column=0, sticky="ew", ipady=2)
        tk.Button(
            date_row,
            text="Сегодня",
            command=lambda: self.test_date_var.set(date.today().strftime(DATE_FORMAT)),
            font=FONT_SMALL,
            bg=BTN_SECONDARY,
            fg=TEXT_PRIMARY,
            activebackground=BTN_SECONDARY_ACTIVE,
            relief="flat",
            padx=10,
            pady=3,
            cursor="hand2",
        ).grid(row=0, column=1, padx=(6, 0))

        tk.Label(
            reg_card, text="Время на тест (мин.):", font=FONT_BASE, bg=BG_CARD, fg=TEXT_PRIMARY
        ).grid(row=4, column=0, sticky="w", padx=(0, 12), pady=6)
        ttk.Combobox(
            reg_card,
            textvariable=self.test_minutes_var,
            values=("1", "3", "5", "10", "15"),
            state="readonly",
            width=10,
            font=FONT_BASE,
            style="App.TCombobox",
        ).grid(row=4, column=1, sticky="w", pady=6)

        tk.Label(
            reg_card,
            textvariable=self.available_questions_var,
            font=FONT_BUTTON,
            bg="#EEF2FF",
            fg="#3730A3",
            padx=10,
            pady=6,
            relief="solid",
            bd=1,
            anchor="w",
        ).grid(row=5, column=0, columnspan=2, sticky="ew", pady=(10, 12))

        self.start_test_button = tk.Button(
            reg_card,
            text="Начать тестирование",
            command=self.start_test,
            font=FONT_BUTTON,
            bg=BTN_PRIMARY,
            fg="#FFFFFF",
            activebackground=BTN_PRIMARY_ACTIVE,
            activeforeground="#FFFFFF",
            relief="flat",
            padx=18,
            pady=9,
            cursor="hand2",
        )
        self.start_test_button.grid(row=6, column=0, columnspan=2, sticky="ew")

        # --- Подэкран Б: Активное прохождение теста ---
        self.active_test_panel = tk.Frame(parent, bg=BG_MAIN)

        # Нижняя панель навигации и завершения (side="bottom")
        nav_bar = tk.Frame(self.active_test_panel, bg=BG_MAIN)
        nav_bar.pack(side="bottom", fill="x", pady=(10, 0))

        self.prev_q_button = tk.Button(
            nav_bar,
            text="← Предыдущий вопрос",
            command=self.prev_question,
            font=FONT_BUTTON,
            bg=BTN_SECONDARY,
            fg=TEXT_PRIMARY,
            activebackground=BTN_SECONDARY_ACTIVE,
            relief="flat",
            padx=16,
            pady=8,
            cursor="hand2",
        )
        self.prev_q_button.pack(side="left", padx=(0, 8))

        self.next_q_button = tk.Button(
            nav_bar,
            text="Следующий вопрос →",
            command=self.next_question,
            font=FONT_BUTTON,
            bg=BTN_PRIMARY,
            fg="#FFFFFF",
            activebackground=BTN_PRIMARY_ACTIVE,
            activeforeground="#FFFFFF",
            relief="flat",
            padx=16,
            pady=8,
            cursor="hand2",
        )
        self.next_q_button.pack(side="left")

        self.finish_test_button = tk.Button(
            nav_bar,
            text="Завершить тест",
            command=self.request_finish_test,
            font=FONT_BUTTON,
            bg=BTN_SUCCESS,
            fg="#FFFFFF",
            activebackground=BTN_SUCCESS_ACTIVE,
            activeforeground="#FFFFFF",
            relief="flat",
            padx=20,
            pady=8,
            cursor="hand2",
        )
        self.finish_test_button.pack(side="right")

        # Верхняя информационная полоса с таймером и индикатором прогресса
        status_card = tk.Frame(
            self.active_test_panel, bg=BG_CARD, relief="groove", bd=1, padx=14, pady=10
        )
        status_card.pack(fill="x", pady=(0, 10))

        row_top = tk.Frame(status_card, bg=BG_CARD)
        row_top.pack(fill="x")

        tk.Label(
            row_top,
            textvariable=self.test_header_info_var,
            font=FONT_SECTION,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
        ).pack(side="left")

        self.timer_label = tk.Label(
            row_top,
            textvariable=self.timer_var,
            font=FONT_TIMER,
            bg="#EEF2FF",
            fg="#3730A3",
            padx=12,
            pady=3,
            relief="solid",
            bd=1,
        )
        self.timer_label.pack(side="right")

        row_mid = tk.Frame(status_card, bg=BG_CARD)
        row_mid.pack(fill="x", pady=(8, 4))

        tk.Label(
            row_mid,
            textvariable=self.question_counter_var,
            font=FONT_BUTTON,
            bg=BG_CARD,
            fg=BTN_PRIMARY,
        ).pack(side="left")

        tk.Label(
            row_mid,
            textvariable=self.answered_counter_var,
            font=FONT_BASE,
            bg=BG_CARD,
            fg=TEXT_SECONDARY,
        ).pack(side="right")

        self.progress_bar = ttk.Progressbar(
            status_card,
            orient="horizontal",
            mode="determinate",
            style="App.Horizontal.TProgressbar",
        )
        self.progress_bar.pack(fill="x", pady=(2, 0))

        # Карточка текущего вопроса и 4 Radiobutton
        question_card = tk.LabelFrame(
            self.active_test_panel,
            text=" Текущий вопрос ",
            font=FONT_SECTION,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            relief="groove",
            bd=1,
            padx=20,
            pady=16,
        )
        question_card.pack(fill="both", expand=True)

        q_head = tk.Frame(question_card, bg=BG_CARD)
        q_head.pack(fill="x", pady=(0, 12))

        tk.Label(
            q_head,
            textvariable=self.question_points_var,
            font=FONT_SMALL,
            bg="#E0E7FF",
            fg="#3730A3",
            padx=8,
            pady=2,
        ).pack(side="right")

        tk.Label(
            question_card,
            textvariable=self.question_text_var,
            font=FONT_QUESTION,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            wraplength=980,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(0, 16))

        self.option_radios: list[tk.Radiobutton] = []
        for idx in range(4):
            rb = tk.Radiobutton(
                question_card,
                text="",
                variable=self.current_answer_var,
                value=idx,
                command=self._save_current_answer,
                font=FONT_OPTION,
                bg="#F8FAFC",
                fg=TEXT_PRIMARY,
                activebackground="#EEF2FF",
                selectcolor="#FFFFFF",
                anchor="w",
                justify="left",
                wraplength=940,
                padx=12,
                pady=10,
                relief="solid",
                bd=1,
                cursor="hand2",
            )
            rb.pack(fill="x", pady=5)
            self.option_radios.append(rb)

    def _build_question_bank_tab(self, parent: tk.Widget) -> None:
        """Вкладка «Банк вопросов» (доступна только для роли «Преподаватель»)."""
        left = tk.LabelFrame(
            parent,
            text=" Редактор вопроса ",
            font=FONT_SECTION,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            relief="groove",
            bd=1,
            padx=10,
            pady=8,
            width=430,
        )
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)

        # Нижние кнопки редактора (side="bottom")
        ed_btns = tk.Frame(left, bg=BG_CARD)
        ed_btns.pack(side="bottom", fill="x", pady=(6, 0))

        tk.Label(
            ed_btns,
            textvariable=self.q_edit_hint_var,
            font=FONT_SMALL,
            bg=BG_CARD,
            fg="#B45309",
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        row_btn = tk.Frame(ed_btns, bg=BG_CARD)
        row_btn.pack(fill="x")

        self.q_save_button = tk.Button(
            row_btn,
            text="Добавить вопрос",
            command=self.save_question_form,
            font=FONT_BUTTON,
            bg=BTN_PRIMARY,
            fg="#FFFFFF",
            activebackground=BTN_PRIMARY_ACTIVE,
            activeforeground="#FFFFFF",
            relief="flat",
            padx=12,
            pady=7,
            cursor="hand2",
        )
        self.q_save_button.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.q_clear_button = tk.Button(
            row_btn,
            text="Очистить",
            command=self.clear_question_form,
            font=FONT_BUTTON,
            bg=BTN_SECONDARY,
            fg=TEXT_PRIMARY,
            activebackground=BTN_SECONDARY_ACTIVE,
            relief="flat",
            padx=12,
            pady=7,
            cursor="hand2",
        )
        self.q_clear_button.pack(side="left")

        # Поля редактора
        form_inner = tk.Frame(left, bg=BG_CARD)
        form_inner.pack(fill="both", expand=True)
        form_inner.columnconfigure(1, weight=1)

        tk.Label(form_inner, text="Дисциплина:*", font=FONT_BASE, bg=BG_CARD, fg=TEXT_PRIMARY).grid(
            row=0, column=0, sticky="w", padx=(0, 8), pady=3
        )
        self.q_discipline_combo = ttk.Combobox(
            form_inner,
            textvariable=self.q_discipline_var,
            values=DEFAULT_DISCIPLINES,
            font=FONT_BASE,
            style="App.TCombobox",
        )
        self.q_discipline_combo.grid(row=0, column=1, sticky="ew", pady=3)

        tk.Label(form_inner, text="Текст вопроса:*", font=FONT_BASE, bg=BG_CARD, fg=TEXT_PRIMARY).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(6, 2)
        )
        self.q_text_box = tk.Text(
            form_inner,
            height=4,
            font=FONT_BASE,
            bg="#FFFFFF",
            fg=TEXT_PRIMARY,
            relief="solid",
            bd=1,
            wrap="word",
            padx=5,
            pady=4,
        )
        self.q_text_box.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 6))

        tk.Label(
            form_inner,
            text="Варианты ответа (отметьте правильный):",
            font=FONT_BUTTON,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
        ).grid(row=3, column=0, columnspan=2, sticky="w", pady=(2, 4))

        for i in range(4):
            rb = tk.Radiobutton(
                form_inner,
                text=f"Вариант {i + 1}:",
                variable=self.q_correct_var,
                value=i,
                font=FONT_BASE,
                bg=BG_CARD,
                fg=TEXT_PRIMARY,
                activebackground=BG_CARD,
                selectcolor=BG_CARD,
                cursor="hand2",
            )
            rb.grid(row=4 + i, column=0, sticky="w", padx=(0, 6), pady=3)
            make_entry(form_inner, self.q_option_vars[i]).grid(
                row=4 + i, column=1, sticky="ew", pady=3, ipady=1
            )

        tk.Label(form_inner, text="Баллы за вопрос:*", font=FONT_BASE, bg=BG_CARD, fg=TEXT_PRIMARY).grid(
            row=8, column=0, sticky="w", padx=(0, 8), pady=(8, 3)
        )
        make_entry(form_inner, self.q_points_var, width=8).grid(
            row=8, column=1, sticky="w", pady=(8, 3), ipady=1
        )

        # Правая часть: таблица банка вопросов
        right = tk.LabelFrame(
            parent,
            text=" Банк вопросов ",
            font=FONT_SECTION,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            relief="groove",
            bd=1,
            padx=8,
            pady=8,
        )
        right.pack(side="left", fill="both", expand=True)

        bank_actions = tk.Frame(right, bg=BG_CARD)
        bank_actions.pack(side="bottom", fill="x", pady=(8, 0))

        self.q_preview_button = tk.Button(
            bank_actions,
            text="Просмотр",
            command=self.preview_selected_question,
            font=FONT_BUTTON,
            bg=BTN_SECONDARY,
            fg=TEXT_PRIMARY,
            activebackground=BTN_SECONDARY_ACTIVE,
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        )
        self.q_preview_button.pack(side="left", padx=(0, 6))

        self.q_edit_button = tk.Button(
            bank_actions,
            text="Редактировать",
            command=self.edit_selected_question,
            font=FONT_BUTTON,
            bg=BTN_PRIMARY,
            fg="#FFFFFF",
            activebackground=BTN_PRIMARY_ACTIVE,
            activeforeground="#FFFFFF",
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        )
        self.q_edit_button.pack(side="left", padx=(0, 6))

        self.q_delete_button = tk.Button(
            bank_actions,
            text="Удалить вопрос",
            command=self.delete_selected_question,
            font=FONT_BUTTON,
            bg=BTN_DANGER,
            fg="#FFFFFF",
            activebackground=BTN_DANGER_ACTIVE,
            activeforeground="#FFFFFF",
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        )
        self.q_delete_button.pack(side="left")

        bank_wrap = tk.Frame(right, bg=BG_CARD)
        bank_wrap.pack(fill="both", expand=True)
        bank_wrap.rowconfigure(0, weight=1)
        bank_wrap.columnconfigure(0, weight=1)

        self.bank_tree = ttk.Treeview(
            bank_wrap,
            columns=("id", "discipline", "text", "correct", "points"),
            show="headings",
            selectmode="browse",
            style="App.Treeview",
        )
        for cid, txt, w, anc, st in (
            ("id", "ID", 45, "center", False),
            ("discipline", "Дисциплина", 160, "w", True),
            ("text", "Текст вопроса", 260, "w", True),
            ("correct", "Правильный ответ", 160, "w", True),
            ("points", "Баллы", 60, "center", False),
        ):
            self.bank_tree.heading(cid, text=txt, anchor=anc)
            self.bank_tree.column(cid, width=w, minwidth=40, anchor=anc, stretch=st)

        by = ttk.Scrollbar(bank_wrap, orient="vertical", command=self.bank_tree.yview)
        bx = ttk.Scrollbar(bank_wrap, orient="horizontal", command=self.bank_tree.xview)
        self.bank_tree.configure(yscrollcommand=by.set, xscrollcommand=bx.set)
        self.bank_tree.grid(row=0, column=0, sticky="nsew")
        by.grid(row=0, column=1, sticky="ns")
        bx.grid(row=1, column=0, sticky="ew")

    def _build_results_tab(self, parent: tk.Widget) -> None:
        """Вкладка «Журнал результатов» с поиском, фильтрацией и сортировкой."""
        filter_box = tk.LabelFrame(
            parent,
            text=" Поиск, фильтрация и сортировка результатов ",
            font=FONT_SECTION,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            relief="groove",
            bd=1,
            padx=10,
            pady=6,
        )
        filter_box.pack(fill="x", pady=(0, 8))
        filter_box.columnconfigure(1, weight=2)
        filter_box.columnconfigure(3, weight=1)
        filter_box.columnconfigure(5, weight=1)

        tk.Label(filter_box, text="Ф.И.О.:", font=FONT_BASE, bg=BG_CARD, fg=TEXT_PRIMARY).grid(
            row=0, column=0, sticky="w", padx=(0, 6), pady=3
        )
        make_entry(filter_box, self.search_name_var).grid(
            row=0, column=1, sticky="ew", padx=(0, 10), pady=3, ipady=1
        )

        tk.Label(filter_box, text="Группа:", font=FONT_BASE, bg=BG_CARD, fg=TEXT_PRIMARY).grid(
            row=0, column=2, sticky="w", padx=(0, 6), pady=3
        )
        make_entry(filter_box, self.search_group_var, width=14).grid(
            row=0, column=3, sticky="ew", padx=(0, 10), pady=3, ipady=1
        )

        self.reset_search_button = tk.Button(
            filter_box,
            text="Сбросить поиск",
            command=self.reset_results_filters,
            font=FONT_BUTTON,
            bg=BTN_SECONDARY,
            fg=TEXT_PRIMARY,
            activebackground=BTN_SECONDARY_ACTIVE,
            relief="flat",
            padx=12,
            pady=3,
            cursor="hand2",
        )
        self.reset_search_button.grid(row=0, column=4, columnspan=2, sticky="ew", pady=3)

        tk.Label(filter_box, text="Дисциплина:", font=FONT_BASE, bg=BG_CARD, fg=TEXT_PRIMARY).grid(
            row=1, column=0, sticky="w", padx=(0, 6), pady=3
        )
        self.filter_discipline_combo = ttk.Combobox(
            filter_box,
            textvariable=self.filter_discipline_var,
            values=("Все дисциплины", *DEFAULT_DISCIPLINES),
            state="readonly",
            font=FONT_BASE,
            style="App.TCombobox",
        )
        self.filter_discipline_combo.grid(row=1, column=1, sticky="ew", padx=(0, 10), pady=3)

        tk.Label(filter_box, text="Оценка:", font=FONT_BASE, bg=BG_CARD, fg=TEXT_PRIMARY).grid(
            row=1, column=2, sticky="w", padx=(0, 6), pady=3
        )
        ttk.Combobox(
            filter_box,
            textvariable=self.filter_grade_var,
            values=("Все оценки", "5", "4", "3", "2"),
            state="readonly",
            width=12,
            font=FONT_BASE,
            style="App.TCombobox",
        ).grid(row=1, column=3, sticky="ew", padx=(0, 10), pady=3)

        tk.Label(filter_box, text="Сортировка:", font=FONT_BASE, bg=BG_CARD, fg=TEXT_PRIMARY).grid(
            row=1, column=4, sticky="w", padx=(0, 6), pady=3
        )
        ttk.Combobox(
            filter_box,
            textvariable=self.sort_results_var,
            values=SORT_OPTIONS,
            state="readonly",
            width=22,
            font=FONT_BASE,
            style="App.TCombobox",
        ).grid(row=1, column=5, sticky="ew", pady=3)

        # Нижняя полоса действий журнала (side="bottom")
        res_footer = tk.Frame(parent, bg=BG_MAIN)
        res_footer.pack(side="bottom", fill="x", pady=(8, 0))

        self.open_result_button = tk.Button(
            res_footer,
            text="Показать подробности результата",
            command=self.open_selected_result,
            font=FONT_BUTTON,
            bg=BTN_PRIMARY,
            fg="#FFFFFF",
            activebackground=BTN_PRIMARY_ACTIVE,
            activeforeground="#FFFFFF",
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
        )
        self.open_result_button.pack(side="left")

        tk.Label(
            res_footer,
            textvariable=self.results_count_var,
            font=FONT_SMALL,
            bg=BG_MAIN,
            fg=TEXT_SECONDARY,
        ).pack(side="right")

        # Таблица результатов (7 обязательных столбцов)
        table_box = tk.LabelFrame(
            parent,
            text=" Таблица результатов тестирования (двойной клик — подробности) ",
            font=FONT_SECTION,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            relief="groove",
            bd=1,
            padx=8,
            pady=6,
        )
        table_box.pack(fill="both", expand=True)
        table_box.rowconfigure(0, weight=1)
        table_box.columnconfigure(0, weight=1)

        self.results_tree = ttk.Treeview(
            table_box,
            columns=("name", "group", "discipline", "correct", "percent", "grade", "date"),
            show="headings",
            selectmode="browse",
            style="App.Treeview",
        )
        for cid, txt, w, anc, st in (
            ("name", "Ф.И.О.", 230, "w", True),
            ("group", "Группа", 105, "center", False),
            ("discipline", "Дисциплина", 210, "w", True),
            ("correct", "Правильные ответы", 145, "center", False),
            ("percent", "Процент", 95, "center", False),
            ("grade", "Оценка", 80, "center", False),
            ("date", "Дата", 105, "center", False),
        ):
            self.results_tree.heading(cid, text=txt, anchor=anc)
            self.results_tree.column(cid, width=w, minwidth=65, anchor=anc, stretch=st)

        self.results_tree.tag_configure("grade_5", background="#DCFCE7", foreground="#166534")
        self.results_tree.tag_configure("grade_4", background="#DBEAFE", foreground="#1E3A8A")
        self.results_tree.tag_configure("grade_3", background="#FEF3C7", foreground="#92400E")
        self.results_tree.tag_configure("grade_2", background="#FEE2E2", foreground="#991B1B")

        ry = ttk.Scrollbar(table_box, orient="vertical", command=self.results_tree.yview)
        rx = ttk.Scrollbar(table_box, orient="horizontal", command=self.results_tree.xview)
        self.results_tree.configure(yscrollcommand=ry.set, xscrollcommand=rx.set)
        self.results_tree.grid(row=0, column=0, sticky="nsew")
        ry.grid(row=0, column=1, sticky="ns")
        rx.grid(row=1, column=0, sticky="ew")

    def _bind_events(self) -> None:
        self.auth_password_entry.bind("<Return>", lambda _e: self.login())
        self.discipline_var.trace_add("write", lambda *_a: self._update_available_questions_hint())
        self.bank_tree.bind("<Double-1>", lambda _e: self.preview_selected_question())
        self.results_tree.bind("<Double-1>", lambda _e: self.open_selected_result())

        for var in (
            self.search_name_var,
            self.search_group_var,
            self.filter_discipline_var,
            self.filter_grade_var,
            self.sort_results_var,
        ):
            var.trace_add("write", lambda *_a: self.refresh_results_table())

    # --- Загрузка и сохранение CSV ---

    def load_data(self) -> None:
        try:
            self.questions = load_questions_from_csv(self.questions_file)
        except StorageError as exc:
            self.questions = []
            messagebox.showerror("Ошибка загрузки вопросов", str(exc))

        try:
            self.results = load_results_from_csv(self.results_file)
        except StorageError as exc:
            self.results = []
            messagebox.showerror("Ошибка загрузки результатов", str(exc))

        self._sync_disciplines()
        self.refresh_question_bank()
        self.refresh_results_table()

    def _save_questions(self) -> bool:
        try:
            save_questions_to_csv(self.questions_file, self.questions)
        except StorageError as exc:
            messagebox.showerror("Ошибка сохранения вопросов", str(exc))
            return False
        return True

    def _save_results(self) -> bool:
        try:
            save_results_to_csv(self.results_file, self.results)
        except StorageError as exc:
            messagebox.showerror("Ошибка сохранения результатов", str(exc))
            return False
        return True

    def _sync_disciplines(self) -> None:
        disciplines = list(DEFAULT_DISCIPLINES)
        for q in self.questions:
            if q.discipline and q.discipline not in disciplines:
                disciplines.append(q.discipline)
        for r in self.results:
            if r.discipline and r.discipline not in disciplines:
                disciplines.append(r.discipline)

        self.discipline_combobox.configure(values=disciplines)
        self.q_discipline_combo.configure(values=disciplines)
        self.filter_discipline_combo.configure(values=("Все дисциплины", *disciplines))

        if not self.discipline_var.get() and disciplines:
            self.discipline_var.set(disciplines[0])
        if not self.q_discipline_var.get() and disciplines:
            self.q_discipline_var.set(disciplines[0])
        self._update_available_questions_hint()

    def _update_available_questions_hint(self) -> None:
        disc = self.discipline_var.get().strip()
        count = sum(1 for q in self.questions if q.discipline == disc)
        self.available_questions_var.set(
            f"Дисциплина «{disc}» · Доступно вопросов: {count}"
            if disc
            else "Выберите дисциплину"
        )

    # --- Авторизация и управление ролями ---

    def _update_auth_fields(self) -> None:
        if self.auth_role_var.get() == ROLE_TEACHER:
            self.password_container.pack(fill="x", pady=(4, 0), before=self.login_button)
            self.auth_password_entry.focus_set()
        else:
            self.password_container.pack_forget()

    def show_auth_screen(self) -> None:
        self._stop_timer()
        self.test_active = False
        self.current_role = None
        self.role_badge_var.set("Не авторизован")
        self.switch_role_button.pack_forget()
        self.workspace_frame.pack_forget()
        self.auth_frame.pack(fill="both", expand=True)
        self.auth_password_var.set("")
        self._update_auth_fields()

    def login(self) -> bool:
        role = self.auth_role_var.get()
        if role == ROLE_TEACHER:
            if self.auth_password_var.get() != DEFAULT_TEACHER_PASSWORD:
                messagebox.showerror(
                    "Ошибка авторизации",
                    "Неверный пароль преподавателя.",
                )
                return False

        self.current_role = role
        self.role_badge_var.set(f"Роль: {role}")
        self.switch_role_button.pack(side="left")
        self.auth_frame.pack_forget()

        # Пересобираем доступные вкладки строго по роли пользователя
        for tab_id in self.notebook.tabs():
            self.notebook.forget(tab_id)

        if role == ROLE_TEACHER:
            self.notebook.add(self.bank_tab, text="  Банк вопросов  ")
            self.notebook.add(self.results_tab, text="  Журнал результатов  ")
            self.notebook.add(self.testing_tab, text="  Тестирование  ")
        else:
            self.notebook.add(self.testing_tab, text="  Тестирование  ")
            self.notebook.add(self.results_tab, text="  Журнал результатов  ")

        self.workspace_frame.pack(fill="both", expand=True)
        self._show_start_test_panel()
        self.refresh_question_bank()
        self.refresh_results_table()
        return True

    def logout_to_auth(self) -> None:
        if self.test_active:
            if not messagebox.askyesno(
                "Прервать тест?",
                "Тестирование ещё не завершено. Вы действительно хотите выйти к экрану входа?",
            ):
                return
        self.show_auth_screen()

    # --- Прохождение теста, навигация, Progressbar, таймер ---

    def _show_start_test_panel(self) -> None:
        self._stop_timer()
        self.test_active = False
        self.active_test_panel.pack_forget()
        self.start_test_panel.pack(fill="both", expand=True)
        self._update_available_questions_hint()

    def start_test(self, duration_seconds: int | None = None) -> bool:
        """Проверяет регистрацию студента и запускает тестирование с таймером."""
        try:
            reg = validate_student_registration(
                student_name=self.student_name_var.get(),
                group_name=self.group_name_var.get(),
                discipline=self.discipline_var.get(),
                test_date_raw=self.test_date_var.get(),
            )
        except ValidationError as exc:
            messagebox.showerror("Ошибка регистрации", str(exc))
            return False

        discipline_questions = [
            q for q in self.questions if q.discipline == reg["discipline"]
        ]
        if not discipline_questions:
            messagebox.showwarning(
                "Нет вопросов",
                f"По дисциплине «{reg['discipline']}» в банке пока нет вопросов.",
            )
            return False

        if duration_seconds is None:
            try:
                minutes = int(self.test_minutes_var.get())
                if minutes <= 0:
                    raise ValueError
            except ValueError:
                minutes = DEFAULT_TEST_MINUTES
            duration_seconds = minutes * 60

        self.session_student = reg
        self.session_questions = list(discipline_questions)
        self.session_answers = {}
        self.current_q_index = 0
        self.remaining_seconds = max(1, duration_seconds)
        self.test_active = True

        self.test_header_info_var.set(
            f"{reg['student_name']}  ·  Группа: {reg['group_name']}  ·  {reg['discipline']}"
        )
        self.progress_bar.configure(maximum=len(self.session_questions), value=1)

        self.start_test_panel.pack_forget()
        self.active_test_panel.pack(fill="both", expand=True)

        self._render_current_question()
        self._update_timer_display()
        self._schedule_timer_tick()
        return True

    def _render_current_question(self) -> None:
        """Отображает текущий вопрос, восстанавливает ранее выбранный ответ и обновляет Progressbar."""
        total = len(self.session_questions)
        question = self.session_questions[self.current_q_index]

        self.question_counter_var.set(f"Вопрос {self.current_q_index + 1} из {total}")
        self.answered_counter_var.set(f"Отвечено: {len(self.session_answers)} из {total}")
        self.progress_bar.configure(value=self.current_q_index + 1)

        self.question_text_var.set(question.text)
        self.question_points_var.set(f"Баллов за вопрос: {question.points}")

        saved_choice = self.session_answers.get(self.current_q_index, -1)
        self.current_answer_var.set(saved_choice)

        for idx, rb in enumerate(self.option_radios):
            rb.configure(text=f"{idx + 1}. {question.options[idx]}")

        self.prev_q_button.configure(
            state="normal" if self.current_q_index > 0 else "disabled"
        )
        self.next_q_button.configure(
            state="normal" if self.current_q_index < total - 1 else "disabled"
        )

    def _save_current_answer(self) -> None:
        choice = self.current_answer_var.get()
        if choice in (0, 1, 2, 3):
            self.session_answers[self.current_q_index] = choice
            total = len(self.session_questions)
            self.answered_counter_var.set(f"Отвечено: {len(self.session_answers)} из {total}")

    def prev_question(self) -> None:
        if not self.test_active or self.current_q_index <= 0:
            return
        self._save_current_answer()
        self.current_q_index -= 1
        self._render_current_question()

    def next_question(self) -> None:
        if not self.test_active or self.current_q_index >= len(self.session_questions) - 1:
            return
        self._save_current_answer()
        self.current_q_index += 1
        self._render_current_question()

    def _schedule_timer_tick(self) -> None:
        self._stop_timer()
        self._timer_after_id = self.root.after(1000, self._on_timer_tick)

    def _stop_timer(self) -> None:
        if self._timer_after_id is not None:
            try:
                self.root.after_cancel(self._timer_after_id)
            except tk.TclError:
                pass
            self._timer_after_id = None

    def _update_timer_display(self) -> None:
        mins, secs = divmod(max(0, self.remaining_seconds), 60)
        self.timer_var.set(f"Осталось времени: {mins:02d}:{secs:02d}")
        if self.remaining_seconds <= 30:
            self.timer_label.configure(bg="#FEE2E2", fg="#991B1B")
        else:
            self.timer_label.configure(bg="#EEF2FF", fg="#3730A3")

    def _on_timer_tick(self) -> None:
        self._timer_after_id = None
        if not self.test_active:
            return
        self.remaining_seconds -= 1
        self._update_timer_display()
        if self.remaining_seconds <= 0:
            self.complete_test(timed_out=True)
        else:
            self._schedule_timer_tick()

    def request_finish_test(self) -> bool:
        """Завершает тест по кнопке, запрашивая подтверждение при наличии пропущенных вопросов."""
        if not self.test_active:
            return False
        self._save_current_answer()
        unanswered = len(self.session_questions) - len(self.session_answers)
        if unanswered > 0:
            confirmed = messagebox.askyesno(
                "Остались вопросы без ответа",
                f"Вы не ответили на {unanswered} вопрос(ов).\n"
                "Всё равно завершить тестирование?",
            )
            if not confirmed:
                return False
        self.complete_test(timed_out=False)
        return True

    def complete_test(self, timed_out: bool = False) -> TestResultDialog | None:
        """Подводит итоги теста, сохраняет результат в CSV и открывает окно результата."""
        if not self.test_active:
            return None

        self._save_current_answer()
        self._stop_timer()
        self.test_active = False

        result = evaluate_test(
            result_id=next_result_id(self.results),
            student_name=self.session_student["student_name"],
            group_name=self.session_student["group_name"],
            discipline=self.session_student["discipline"],
            test_date=self.session_student["test_date"],
            questions=self.session_questions,
            selected_answers=self.session_answers,
            timed_out=timed_out,
        )
        self.results.append(result)
        self._save_results()
        self._sync_disciplines()
        self.refresh_results_table()
        self._show_start_test_panel()

        if timed_out:
            messagebox.showwarning(
                "Время вышло",
                "Время на выполнение теста истекло. Тест завершён автоматически.",
            )

        return TestResultDialog(self.root, result)

    # --- Управление банком вопросов (только Преподаватель) ---

    def _ensure_teacher_access(self) -> bool:
        if self.current_role != ROLE_TEACHER:
            messagebox.showerror(
                "Доступ запрещён",
                "Редактирование банка вопросов доступно только преподавателю.",
            )
            return False
        return True

    def save_question_form(self) -> bool:
        if not self._ensure_teacher_access():
            return False

        try:
            validated = validate_question_data(
                discipline_raw=self.q_discipline_var.get(),
                text_raw=self.q_text_box.get("1.0", "end-1c"),
                options_raw=[v.get() for v in self.q_option_vars],
                correct_index=self.q_correct_var.get(),
                points_raw=self.q_points_var.get(),
            )
        except ValidationError as exc:
            messagebox.showerror("Ошибка заполнения вопроса", str(exc))
            return False

        if self.editing_question_id is None:
            new_q = Question(question_id=next_question_id(self.questions), **validated)
            self.questions.append(new_q)
            msg = f"Вопрос №{new_q.question_id} добавлен в банк."
        else:
            for idx, existing in enumerate(self.questions):
                if existing.question_id == self.editing_question_id:
                    self.questions[idx] = Question(
                        question_id=self.editing_question_id, **validated
                    )
                    break
            msg = f"Вопрос №{self.editing_question_id} обновлён."

        self._save_questions()
        self._sync_disciplines()
        self.refresh_question_bank()
        self.clear_question_form()
        messagebox.showinfo("Банк вопросов", msg)
        return True

    def clear_question_form(self) -> None:
        self.editing_question_id = None
        self.q_edit_hint_var.set("")
        self.q_save_button.configure(text="Добавить вопрос", bg=BTN_PRIMARY)
        self.q_text_box.delete("1.0", "end")
        for var in self.q_option_vars:
            var.set("")
        self.q_correct_var.set(0)
        self.q_points_var.set("2")

    def _selected_question(self) -> Question | None:
        sel = self.bank_tree.selection()
        if not sel:
            return None
        try:
            qid = int(sel[0])
        except ValueError:
            return None
        for q in self.questions:
            if q.question_id == qid:
                return q
        return None

    def preview_selected_question(self) -> QuestionPreviewDialog | None:
        question = self._selected_question()
        if question is None:
            messagebox.showwarning("Вопрос не выбран", "Выберите вопрос в таблице для просмотра.")
            return None
        return QuestionPreviewDialog(self.root, question)

    def edit_selected_question(self) -> bool:
        if not self._ensure_teacher_access():
            return False
        question = self._selected_question()
        if question is None:
            messagebox.showwarning("Вопрос не выбран", "Выберите вопрос для редактирования.")
            return False

        self.editing_question_id = question.question_id
        self.q_edit_hint_var.set(f"Редактирование вопроса №{question.question_id}")
        self.q_save_button.configure(text="Сохранить изменения", bg=BTN_SUCCESS)

        self.q_discipline_var.set(question.discipline)
        self.q_text_box.delete("1.0", "end")
        self.q_text_box.insert("1.0", question.text)
        for idx, opt in enumerate(question.options):
            self.q_option_vars[idx].set(opt)
        self.q_correct_var.set(question.correct_index)
        self.q_points_var.set(str(question.points))
        return True

    def delete_selected_question(self) -> bool:
        if not self._ensure_teacher_access():
            return False
        question = self._selected_question()
        if question is None:
            messagebox.showwarning("Вопрос не выбран", "Выберите вопрос для удаления.")
            return False

        if not messagebox.askyesno(
            "Подтверждение удаления",
            f"Удалить вопрос №{question.question_id}?\n«{question.text[:80]}»",
        ):
            return False

        self.questions = [q for q in self.questions if q.question_id != question.question_id]
        if self.editing_question_id == question.question_id:
            self.clear_question_form()

        self._save_questions()
        self._sync_disciplines()
        self.refresh_question_bank()
        return True

    def refresh_question_bank(self) -> None:
        for iid in self.bank_tree.get_children():
            self.bank_tree.delete(iid)
        for q in self.questions:
            self.bank_tree.insert("", "end", iid=str(q.question_id), values=q.to_bank_row())

    # --- Журнал результатов ---

    def reset_results_filters(self) -> None:
        self.search_name_var.set("")
        self.search_group_var.set("")
        self.filter_discipline_var.set("Все дисциплины")
        self.filter_grade_var.set("Все оценки")
        self.sort_results_var.set(SORT_OPTIONS[0])
        self.refresh_results_table()

    def refresh_results_table(self) -> None:
        for iid in self.results_tree.get_children():
            self.results_tree.delete(iid)

        visible = filter_and_sort_results(
            self.results,
            name_query=self.search_name_var.get(),
            group_query=self.search_group_var.get(),
            discipline_filter=self.filter_discipline_var.get(),
            grade_filter=self.filter_grade_var.get(),
            sort_option=self.sort_results_var.get(),
        )
        for res in visible:
            self.results_tree.insert(
                "",
                "end",
                iid=str(res.result_id),
                values=res.to_table_row(),
                tags=(f"grade_{res.grade}",),
            )

        self.results_count_var.set(f"Показано результатов: {len(visible)} из {len(self.results)}")

    def open_selected_result(self) -> TestResultDialog | None:
        sel = self.results_tree.selection()
        if not sel:
            messagebox.showwarning("Запись не выбрана", "Выберите результат в таблице.")
            return None
        try:
            rid = int(sel[0])
        except ValueError:
            return None
        for res in self.results:
            if res.result_id == rid:
                return TestResultDialog(self.root, res)
        return None

    def on_close(self) -> None:
        self._stop_timer()
        self.root.destroy()


def create_app(
    questions_file: str | Path | None = None,
    results_file: str | Path | None = None,
) -> tuple[tk.Tk, StudentTestingApp]:
    """Создаёт и возвращает корневое окно и контроллер приложения."""
    root = tk.Tk()
    app = StudentTestingApp(
        root,
        questions_file=questions_file,
        results_file=results_file,
    )
    return root, app


def run_app() -> None:
    """Запускает главный цикл Tkinter."""
    root, _app = create_app()
    root.mainloop()
