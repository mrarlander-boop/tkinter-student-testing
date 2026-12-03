"""Сохранение и загрузка банка вопросов и журнала результатов в отдельных CSV-файлах."""

import csv
from pathlib import Path
from typing import Sequence

from .models import Question, TestResult, create_default_question_bank


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_QUESTIONS_FILE = DATA_DIR / "questions.csv"
DEFAULT_RESULTS_FILE = DATA_DIR / "results.csv"

QUESTION_FIELDS: tuple[str, ...] = (
    "question_id",
    "discipline",
    "text",
    "option_1",
    "option_2",
    "option_3",
    "option_4",
    "correct_index",
    "points",
)

RESULT_FIELDS: tuple[str, ...] = (
    "result_id",
    "student_name",
    "group_name",
    "discipline",
    "correct_count",
    "wrong_count",
    "total_questions",
    "earned_points",
    "max_points",
    "percentage",
    "grade",
    "test_date",
    "timed_out",
)


class StorageError(RuntimeError):
    """Исключение при ошибках чтения или записи CSV-файлов."""


def save_questions_to_csv(file_path: str | Path, questions: Sequence[Question]) -> None:
    """Сохраняет банк вопросов в отдельный CSV-файл (UTF-8 с BOM)."""
    target = Path(file_path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=QUESTION_FIELDS, delimiter=";")
            writer.writeheader()
            for q in questions:
                writer.writerow(
                    {
                        "question_id": q.question_id,
                        "discipline": q.discipline,
                        "text": q.text,
                        "option_1": q.options[0],
                        "option_2": q.options[1],
                        "option_3": q.options[2],
                        "option_4": q.options[3],
                        "correct_index": q.correct_index,
                        "points": q.points,
                    }
                )
    except (OSError, csv.Error, ValueError) as exc:
        raise StorageError(
            f"Не удалось сохранить банк вопросов в «{target}»: {exc}"
        ) from exc


def load_questions_from_csv(file_path: str | Path) -> list[Question]:
    """Загружает вопросы из CSV или создаёт стартовый банк при отсутствии файла."""
    target = Path(file_path)
    if not target.exists():
        default_questions = create_default_question_bank()
        save_questions_to_csv(target, default_questions)
        return default_questions

    questions: list[Question] = []
    try:
        with target.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, delimiter=";")
            if reader.fieldnames is None:
                return []

            for row_num, row in enumerate(reader, start=2):
                if not row or not any((v or "").strip() for v in row.values()):
                    continue
                try:
                    qid = int((row.get("question_id") or str(row_num - 1)).strip())
                    correct_idx = int((row.get("correct_index") or "0").strip())
                    points = int((row.get("points") or "1").strip())
                except ValueError as exc:
                    raise StorageError(
                        f"Повреждены числовые данные в строке {row_num} файла «{target}»."
                    ) from exc

                if correct_idx not in (0, 1, 2, 3) or points <= 0:
                    raise StorageError(
                        f"Недопустимые значения индекса ответа или баллов в строке {row_num} файла «{target}»."
                    )

                questions.append(
                    Question(
                        question_id=qid,
                        discipline=(row.get("discipline") or "").strip(),
                        text=(row.get("text") or "").strip(),
                        options=(
                            (row.get("option_1") or "").strip(),
                            (row.get("option_2") or "").strip(),
                            (row.get("option_3") or "").strip(),
                            (row.get("option_4") or "").strip(),
                        ),
                        correct_index=correct_idx,
                        points=points,
                    )
                )
    except StorageError:
        raise
    except (OSError, csv.Error, UnicodeError) as exc:
        raise StorageError(
            f"Не удалось загрузить банк вопросов из «{target}»: {exc}"
        ) from exc

    return questions


def save_results_to_csv(file_path: str | Path, results: Sequence[TestResult]) -> None:
    """Сохраняет журнал результатов тестирования в отдельный CSV-файл."""
    target = Path(file_path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=RESULT_FIELDS, delimiter=";")
            writer.writeheader()
            for res in results:
                writer.writerow(
                    {
                        "result_id": res.result_id,
                        "student_name": res.student_name,
                        "group_name": res.group_name,
                        "discipline": res.discipline,
                        "correct_count": res.correct_count,
                        "wrong_count": res.wrong_count,
                        "total_questions": res.total_questions,
                        "earned_points": res.earned_points,
                        "max_points": res.max_points,
                        "percentage": res.percentage,
                        "grade": res.grade,
                        "test_date": res.test_date,
                        "timed_out": "1" if res.timed_out else "0",
                    }
                )
    except (OSError, csv.Error, ValueError) as exc:
        raise StorageError(
            f"Не удалось сохранить результаты в «{target}»: {exc}"
        ) from exc


def load_results_from_csv(file_path: str | Path) -> list[TestResult]:
    """Загружает сохранённые результаты тестирования из CSV."""
    target = Path(file_path)
    if not target.exists():
        return []

    results: list[TestResult] = []
    try:
        with target.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, delimiter=";")
            if reader.fieldnames is None:
                return []

            for row_num, row in enumerate(reader, start=2):
                if not row or not any((v or "").strip() for v in row.values()):
                    continue
                try:
                    rid = int((row.get("result_id") or str(row_num - 1)).strip())
                    correct = int((row.get("correct_count") or "0").strip())
                    wrong = int((row.get("wrong_count") or "0").strip())
                    total = int((row.get("total_questions") or "0").strip())
                    earned = int((row.get("earned_points") or "0").strip())
                    max_pts = int((row.get("max_points") or "0").strip())
                    pct = float((row.get("percentage") or "0").strip())
                    grade = int((row.get("grade") or "2").strip())
                except ValueError as exc:
                    raise StorageError(
                        f"Повреждены числовые данные в строке {row_num} файла «{target}»."
                    ) from exc

                results.append(
                    TestResult(
                        result_id=rid,
                        student_name=(row.get("student_name") or "").strip(),
                        group_name=(row.get("group_name") or "").strip(),
                        discipline=(row.get("discipline") or "").strip(),
                        correct_count=correct,
                        wrong_count=wrong,
                        total_questions=total,
                        earned_points=earned,
                        max_points=max_pts,
                        percentage=pct,
                        grade=grade,
                        test_date=(row.get("test_date") or "").strip(),
                        timed_out=(row.get("timed_out") or "0").strip() == "1",
                    )
                )
    except StorageError:
        raise
    except (OSError, csv.Error, UnicodeError) as exc:
        raise StorageError(
            f"Не удалось загрузить результаты из «{target}»: {exc}"
        ) from exc

    return results
