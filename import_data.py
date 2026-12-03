# import_data.py
import json
from pathlib import Path

from app import QnA, create_app, db


DATA_FILE = Path(__file__).resolve().with_name("data.json")


def format_response(value):
    """Ubah respons berupa teks/objek JSON menjadi teks yang mudah dibaca."""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        return "\n".join(
            f"- {format_response(item)}" for item in value if item is not None
        ).strip()
    if isinstance(value, dict):
        lines = []
        for key, item in value.items():
            if item is None:
                continue
            label = str(key).replace("_", " ").capitalize()
            formatted_item = format_response(item)
            if formatted_item:
                lines.append(f"{label}: {formatted_item}")
        return "\n\n".join(lines)
    return str(value)


def iter_qna(data):
    """Hasilkan pasangan pertanyaan-jawaban dari format lama atau format intents."""
    if isinstance(data, list):
        # Format sederhana: [{"question": "...", "answer": "..."}]
        for item in data:
            if isinstance(item, dict):
                yield item.get("question"), item.get("answer")
        return

    if not isinstance(data, dict) or not isinstance(data.get("intents"), list):
        raise ValueError("Format data.json harus berupa daftar Q&A atau objek berisi 'intents'.")

    for intent in data["intents"]:
        if not isinstance(intent, dict):
            continue
        patterns = intent.get("patterns", [])
        responses = intent.get("responses", [])
        if not isinstance(patterns, list) or not isinstance(responses, list) or not responses:
            continue

        # Kaitkan setiap pola dengan respons pertama yang tersedia untuk intent ini.
        answer = format_response(responses[0])
        for question in patterns:
            yield question, answer


def import_qna_from_json():
    """Impor pola pertanyaan dan respons dari data.json ke database."""
    app = create_app()

    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        print(f"❌ File tidak ditemukan: {DATA_FILE}")
        return 1
    except json.JSONDecodeError as error:
        print(f"❌ JSON tidak valid pada baris {error.lineno}, kolom {error.colno}: {error.msg}")
        return 1

    added_count = 0
    updated_count = 0
    skipped_count = 0

    with app.app_context():
        try:
            for question, answer in iter_qna(data):
                if not isinstance(question, str) or not question.strip() or not answer:
                    skipped_count += 1
                    continue

                question = question.strip()
                answer = format_response(answer)
                if not answer:
                    skipped_count += 1
                    continue

                existing_qna = QnA.query.filter_by(question=question).first()
                if existing_qna:
                    existing_qna.answer = answer
                    updated_count += 1
                else:
                    db.session.add(QnA(question=question, answer=answer))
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
