"""Логика тестирования: валидация, проверка ответов, оценка, поиск, фильтрация и сортировка."""

from datetime import datetime
from typing import Iterable, Sequence

from .models import (
    DATE_FORMAT,
    Question,
    TestResult,
    calculate_grade,
)


class ValidationError(ValueError):
    """Исключение для ошибок валидации данных регистрации или вопроса."""


def validate_date(date_raw: str, field_name: str = "Дата тестирования") -> str:
    """Проверяет дату в формате ДД.ММ.ГГГГ с помощью try/except."""
    cleaned = date_raw.strip()
    if not cleaned:
        raise ValidationError(f"Поле «{field_name}» обязательно для заполнения.")
    try:
        parsed = datetime.strptime(cleaned, DATE_FORMAT).date()
    except ValueError as exc:
        raise ValidationError(
            f"Поле «{field_name}» должно быть в формате ДД.ММ.ГГГГ (например, 03.12.2026)."
        ) from exc
    return parsed.strftime(DATE_FORMAT)


def validate_student_registration(
    student_name: str,
    group_name: str,
    discipline: str,
    test_date_raw: str,
) -> dict:
    """Проверяет заполнение обязательных полей регистрации студента."""
    name = student_name.strip()
    group = group_name.strip()
    disc = discipline.strip()

    if not name:
        raise ValidationError("Поле «Ф.И.О.» обязательно для заполнения.")
    if not group:
        raise ValidationError("Поле «Группа» обязательно для заполнения.")
    if not disc:
        raise ValidationError("Выберите дисциплину для прохождения тестирования.")

    valid_date = validate_date(test_date_raw, "Дата тестирования")
    return {
        "student_name": name,
        "group_name": group,
        "discipline": disc,
        "test_date": valid_date,
    }


def validate_question_data(
    discipline_raw: str,
    text_raw: str,
    options_raw: Sequence[str],
    correct_index: int,
    points_raw: str,
) -> dict:
    """Проверяет поля вопроса перед добавлением или редактированием."""
    discipline = discipline_raw.strip()
    text = text_raw.strip()
    cleaned_options = [opt.strip() for opt in options_raw]

    if not discipline:
        raise ValidationError("Укажите дисциплину для вопроса.")
    if not text:
        raise ValidationError("Введите текст вопроса.")
    if len(cleaned_options) != 4 or any(not opt for opt in cleaned_options):
        raise ValidationError("Заполните все четыре варианта ответа.")
    if correct_index not in (0, 1, 2, 3):
        raise ValidationError("Укажите правильный вариант ответа (1–4).")

    points_clean = points_raw.strip()
    if not points_clean:
        raise ValidationError("Укажите количество баллов за вопрос.")
    try:
        points = int(points_clean)
    except ValueError as exc:
        raise ValidationError("Количество баллов должно быть целым числом.") from exc
    if points <= 0:
        raise ValidationError("Количество баллов должно быть больше 0.")

    return {
        "discipline": discipline,
        "text": text,
        "options": tuple(cleaned_options),
        "correct_index": correct_index,
        "points": points,
    }


def next_question_id(questions: Iterable[Question]) -> int:
    return max((q.question_id for q in questions), default=0) + 1


def next_result_id(results: Iterable[TestResult]) -> int:
    return max((r.result_id for r in results), default=0) + 1


def evaluate_test(
    result_id: int,
    student_name: str,
    group_name: str,
    discipline: str,
    test_date: str,
    questions: Sequence[Question],
    selected_answers: dict[int, int],
    timed_out: bool = False,
) -> TestResult:
    """Проверяет ответы студента, считает баллы, процент выполнения и выставляет оценку."""
    total_questions = len(questions)
    correct_count = 0
    earned_points = 0
    max_points = sum(q.points for q in questions)

    for idx, question in enumerate(questions):
        chosen = selected_answers.get(idx)
        if chosen is not None and chosen == question.correct_index:
            correct_count += 1
            earned_points += question.points

    wrong_count = total_questions - correct_count
    percentage = round((earned_points / max_points) * 100.0, 1) if max_points > 0 else 0.0
    grade = calculate_grade(percentage)

    return TestResult(
        result_id=result_id,
        student_name=student_name,
        group_name=group_name,
        discipline=discipline,
        correct_count=correct_count,
        wrong_count=wrong_count,
        total_questions=total_questions,
        earned_points=earned_points,
        max_points=max_points,
        percentage=percentage,
        grade=grade,
        test_date=test_date,
        timed_out=timed_out,
    )


def _date_sort_key(date_str: str) -> datetime:
    try:
        return datetime.strptime(date_str.strip(), DATE_FORMAT)
    except ValueError:
        return datetime.min


def filter_and_sort_results(
    results: Iterable[TestResult],
    name_query: str = "",
    group_query: str = "",
    discipline_filter: str = "Все дисциплины",
    grade_filter: str = "Все оценки",
    sort_option: str = "По умолчанию",
) -> list[TestResult]:
    """Ищет результаты по Ф.И.О. и группе, фильтрует по дисциплине и оценке, сортирует."""
    n_query = name_query.strip().casefold()
    g_query = group_query.strip().casefold()

    matched: list[TestResult] = []
    for item in results:
        if n_query and n_query not in item.student_name.casefold():
            continue
        if g_query and g_query not in item.group_name.casefold():
            continue
        if discipline_filter and discipline_filter != "Все дисциплины":
            if item.discipline != discipline_filter:
                continue
        if grade_filter and grade_filter != "Все оценки":
            try:
                if item.grade != int(grade_filter):
                    continue
            except ValueError:
                pass
        matched.append(item)

    if sort_option == "Процент (по убыванию)":
        matched.sort(key=lambda r: r.percentage, reverse=True)
    elif sort_option == "Процент (по возрастанию)":
        matched.sort(key=lambda r: r.percentage)
    elif sort_option == "Дата (сначала новые)":
        matched.sort(key=lambda r: (_date_sort_key(r.test_date), r.result_id), reverse=True)
    elif sort_option == "Дата (сначала старые)":
        matched.sort(key=lambda r: (_date_sort_key(r.test_date), r.result_id))

    return matched
