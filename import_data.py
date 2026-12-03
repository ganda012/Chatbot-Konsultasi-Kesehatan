"""Import FAQ data from data.json and optional generated datasets into SQLite.

Run from the repository root with: python import_data.py
The curated data.json takes precedence over duplicate questions in other files.
"""
import json
from pathlib import Path

from app import QnA, create_app, db


BASE_DIR = Path(__file__).resolve().parent
# data.json is required. Extra datasets are optional and are imported when present.
DATA_FILES = (
    (BASE_DIR / "data.json", True),
    (BASE_DIR / "data_tambahan.json", False),
    (BASE_DIR / "data_ribuan.json", False),
)


def format_response(value):
    """Convert strings, lists, and structured response objects to readable text."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        lines = []
        for item in value:
            rendered = format_response(item)
            if rendered:
                lines.append(f"• {rendered}")
        return "\n".join(lines)
    if isinstance(value, dict):
        sections = []
        for key, item in value.items():
            rendered = format_response(item)
            if rendered:
                title = str(key).replace("_", " ").capitalize()
                sections.append(f"{title}:\n{rendered}")
        return "\n\n".join(sections)
    return str(value).strip()


def read_records(path):
    """Read either intent-style JSON or a list of {question, answer} records."""
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    records = []
    if isinstance(data, list):
        for item in data:
            if not isinstance(item, dict):
                continue
            question = item.get("question")
            answer = item.get("answer")
            if isinstance(question, str) and answer not in (None, ""):
                options = answer if isinstance(answer, list) else [answer]
                records.append((question, options))
        return records

    if not isinstance(data, dict) or not isinstance(data.get("intents"), list):
        raise ValueError("format harus berupa daftar Q&A atau objek dengan 'intents'")

    for intent in data["intents"]:
        if not isinstance(intent, dict):
            continue
        patterns = intent.get("patterns", [])
        responses = intent.get("responses", [])
        if not isinstance(patterns, list) or not isinstance(responses, list):
            continue
        options = [format_response(response) for response in responses]
        options = [option for option in options if option]
        if not options:
            continue
        for question in patterns:
            if isinstance(question, str) and question.strip():
                records.append((question.strip(), options))
    return records


def normalize_question(question):
    """Normalize whitespace and case for duplicate detection across JSON files."""
    return " ".join(question.casefold().split())


def collect_records():
    """Load available files, keeping the curated data.json first in priority."""
    records = []
    seen_questions = set()
    skipped = 0

    for path, required in DATA_FILES:
        if not path.is_file():
            if required:
                raise FileNotFoundError(f"File wajib tidak ditemukan: {path.name}")
            print(f"ℹ️ {path.name} tidak ditemukan; dilewati.")
            continue

        try:
            file_records = read_records(path)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
            raise ValueError(f"Gagal membaca {path.name}: {error}") from error

        accepted = 0
        for question, responses in file_records:
            if not isinstance(question, str) or not question.strip():
                skipped += 1
                continue

            question = question.strip()
            key = normalize_question(question)
            if key in seen_questions:
                # Preserve the first (curated) answer if generated data repeats a question.
                skipped += 1
                continue

            options = responses if isinstance(responses, list) else [responses]
            options = [format_response(option) for option in options]
            options = list(dict.fromkeys(option for option in options if option))
            if not options:
                skipped += 1
                continue

            seen_questions.add(key)
            records.append((question, options))
            accepted += 1

        print(f"📄 {path.name}: {accepted} pertanyaan dimuat.")

    return records, skipped


def import_qna_from_json():
    try:
        records, skipped_count = collect_records()
    except (FileNotFoundError, ValueError) as error:
        print(f"❌ {error}")
        return 1

    app = create_app()
    added_count = 0
    updated_count = 0

    with app.app_context():
        try:
            for question, options in records:
                # Keep every response variant. app.py can select one at reply time.
                answer_json = json.dumps(options, ensure_ascii=False)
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

    print("✅ Impor data selesai.")
    print(f"📝 Pertanyaan baru: {added_count}")
    print(f"🔄 Pertanyaan diperbarui: {updated_count}")
    print(f"⚠️ Data dilewati/duplikat: {skipped_count}")
    print(f"📚 Total pertanyaan unik dari file: {len(records)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(import_qna_from_json())
