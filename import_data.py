import json
from pathlib import Path

from app import QnA, create_app, db


BASE_DIR = Path(__file__).resolve().parent
DATA_FILES = (BASE_DIR / "data.json", BASE_DIR / "data_tambahan.json")


def format_response(value):
    """Convert text, arrays, and structured response objects into readable text."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        return "\n".join(
            f"• {format_response(item)}"
            for item in value
            if format_response(item)
        )
    if isinstance(value, dict):
        sections = []
        for key, item in value.items():
            rendered = format_response(item)
            if rendered:
                title = str(key).replace("_", " ").capitalize()
                sections.append(f"{title}:\n{rendered}")
        return "\n\n".join(sections)
    return str(value)


def read_records(path):
    """Return (question, response-options) pairs from supported JSON formats."""
    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        if path.name == "data_tambahan.json":
            return []
        raise

    records = []
    if isinstance(data, list):
        # Legacy format: [{"question": "...", "answer": "..."}]
        for item in data:
            if not isinstance(item, dict):
                continue
            question = item.get("question")
            answer = item.get("answer")
            if question and answer:
                options = answer if isinstance(answer, list) else [answer]
                records.append((question, options))
        return records

    if not isinstance(data, dict) or not isinstance(data.get("intents"), list):
        raise ValueError(f"Format file {path.name} tidak dikenali.")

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


def import_qna_from_json():
    app = create_app()
    records = []

    for path in DATA_FILES:
        try:
            records.extend(read_records(path))
        except FileNotFoundError:
            print(f"❌ File wajib tidak ditemukan: {path}")
            return 1
        except (json.JSONDecodeError, ValueError) as error:
            print(f"❌ Gagal membaca {path.name}: {error}")
            return 1

    added_count = updated_count = skipped_count = 0
    with app.app_context():
        try:
            for question, responses in records:
                if not isinstance(question, str) or not question.strip():
                    skipped_count += 1
                    continue

                options = [format_response(answer) for answer in responses]
                options = [answer for answer in options if answer]
                if not options:
                    skipped_count += 1
                    continue

                question = question.strip()
                # Store all variants as JSON; app.py selects one for each reply.
                answer_json = json.dumps(options, ensure_ascii=False)
                existing = QnA.query.filter_by(question=question).first()
                if existing:
                    existing.answer = answer_json
                    updated_count += 1
                else:
                    db.session.add(QnA(question=question, answer=answer_json))
                    added_count += 1

            db.session.commit()
        except Exception as error:
            db.session.rollback()
            print(f"❌ Gagal menyimpan data ke database: {error}")
            return 1

    print("✅ Impor data selesai.")
    print(f"📝 Pertanyaan baru: {added_count}")
    print(f"🔄 Pertanyaan diperbarui: {updated_count}")
    print(f"⚠️ Data dilewati: {skipped_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(import_qna_from_json())
