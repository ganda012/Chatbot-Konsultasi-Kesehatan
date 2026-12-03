"""Build data_ribuan.json from the repository's current FAQ JSON files.

Run once before removing data.json and data_tambahan.json:
    python build_data_ribuan.py

After validation, data_ribuan.json is the sole input used by app.py and
import_data.py. This script preserves all existing FAQ answer content.
"""
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
SOURCE_FILES = (BASE_DIR / "data.json", BASE_DIR / "data_tambahan.json")
OUTPUT_FILE = BASE_DIR / "data_ribuan.json"


def answer_text(value):
    if isinstance(value, str):
        return value.strip()
    return json.dumps(value, ensure_ascii=False)


def extract_records(path):
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, list):
        records = []
        for row in data:
            if isinstance(row, dict):
                question, answer = row.get("question"), row.get("answer")
                if isinstance(question, str) and answer not in (None, ""):
                    records.append({"question": question.strip(), "answer": answer})
        return records

    if not isinstance(data, dict) or not isinstance(data.get("intents"), list):
        raise ValueError(f"Format {path.name} tidak dikenali; butuh daftar Q&A atau 'intents'.")

    records = []
    for intent in data["intents"]:
        if not isinstance(intent, dict):
            continue
        patterns = intent.get("patterns", [])
        responses = intent.get("responses", [])
        if not isinstance(patterns, list) or not isinstance(responses, list):
            continue
        responses = [response for response in responses if response not in (None, "")]
        if not responses:
            continue
        for question in patterns:
            if isinstance(question, str) and question.strip():
                # Store variants together so the chatbot can choose among them.
                records.append({"question": question.strip(), "answer": responses})
    return records


def main():
    records = []
    seen = set()
    for source in SOURCE_FILES:
        if not source.exists():
            print(f"ℹ️ {source.name} tidak ada; dilewati.")
            continue
        for record in extract_records(source):
            key = " ".join(record["question"].casefold().split())
            if key and key not in seen:
                seen.add(key)
                records.append(record)

    if not records:
        raise SystemExit("❌ Tidak ada data Q&A untuk ditulis ke data_ribuan.json.")

    # Keep a backup rather than silently replacing a previously generated dataset.
    if OUTPUT_FILE.exists():
        backup = OUTPUT_FILE.with_suffix(".json.bak")
        backup.write_bytes(OUTPUT_FILE.read_bytes())
        print(f"Backup dataset lama: {backup.name}")

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(records, file, ensure_ascii=False, indent=2)
        file.write("\n")

    print(f"✅ {len(records)} pertanyaan unik ditulis ke {OUTPUT_FILE.name}.")
    print("Validasi dengan: python -m json.tool data_ribuan.json > /dev/null")
    print("Lalu impor dengan: python import_data.py")
    print("Setelah memastikan app berjalan, hapus data.json dan data_tambahan.json secara manual.")


if __name__ == "__main__":
    main()
