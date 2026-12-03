"""Import FAQ data from data_ribuan.json into SQLite.

Run from the repository root with: python import_data.py
The importer intentionally reads only data_ribuan.json.
"""
import json
from pathlib import Path

from app import QnA, create_app, db


DATA_FILE = Path(__file__).resolve().with_name("data_ribuan.json")


def read_records():
    """Load a flat Q&A list or an intents-style JSON document."""
    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError as error:
        raise ValueError(
            f"File wajib tidak ditemukan: {DATA_FILE.name}. Jalankan "
            "python build_data_ribuan.py terlebih dahulu."
        ) from error
    except json.JSONDecodeError as error:
        raise ValueError(
            f"JSON tidak valid pada baris {error.lineno}, kolom {error.colno}: {error.msg}"
        ) from error

    if isinstance(data, dict):
        data = data.get("intents")
        if not isinstance(data, list):
            raise ValueError("Objek JSON harus berisi daftar 'intents'.")
        records = []
        for intent in data:
            if not isinstance(intent, dict):
                continue
            patterns = intent.get("patterns", [])
            responses = intent.get("responses", [])
            if not isinstance(patterns, list) or not isinstance(responses, list):
                continue
            answer_options = [answer for answer in responses if answer not in (None, "")]
            for question in patterns:
                records.append((question, answer_options))
        return records

    if isinstance(data, list):
        records = []
        for item in data:
            if not isinstance(item, dict):
                continue
            question = item.get("question")
            answer = item.get("answer")
            answers = answer if isinstance(answer, list) else [answer]
            records.append((question, answers))
        return records

    raise ValueError("Format data_ribuan.json harus berupa daftar Q&A atau objek intents.")


def to_text(value):
    """Serialize nested response values as readable JSON for app.py to format."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return json.dumps(value, ensure_ascii=False)


def normalize_question(question):
    return " ".join(question.casefold().split())


def import_qna_from_json():
    try:
        records = read_records()
    except ValueError as error:
        print(f"❌ {error}")
        return 1

    # Deduplicate before touching the database; preserve the first answer for a question.
    unique_records = {}
    skipped_count = 0
    for question, answers in records:
        if not isinstance(question, str) or not question.strip():
            skipped_count += 1
            continue
        question = question.strip()
        if len(question) > 500:
            print(f"⚠️ Pertanyaan melebihi 500 karakter dan dilewati: {question[:60]}…")
            skipped_count += 1
            continue
        if not isinstance(answers, list):
            answers = [answers]
        clean_answers = list(dict.fromkeys(
            text for text in (to_text(answer) for answer in answers) if text
        ))
        if not clean_answers:
            skipped_count += 1
            continue
        unique_records.setdefault(normalize_question(question), (question, clean_answers))

    app = create_app()
    added_count = updated_count = 0
    with app.app_context():
        try:
            for question, answers in unique_records.values():
                answer_json = json.dumps(answers, ensure_ascii=False)
                existing = QnA.query.filter_by(question=question).first()
                if existing:
                    if existing.answer != answer_json:
                        existing.answer = answer_json
                        updated_count += 1
                else:
                    db.session.add(QnA(question=question, answer=answer_json))
                    added_count += 1
            db.session.commit()
        except Exception as error:
            db.session.rollback()
            print(f"❌ Impor dibatalkan; perubahan database di-rollback: {error}")
            return 1

    print("✅ Impor data_ribuan.json selesai.")
    print(f"📝 Pertanyaan baru: {added_count}")
    print(f"🔄 Pertanyaan diperbarui: {updated_count}")
    print(f"⚠️ Data dilewati/duplikat: {skipped_count}")
    print(f"📚 Total pertanyaan unik: {len(unique_records)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(import_qna_from_json())
