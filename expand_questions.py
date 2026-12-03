"""Expand FAQ phrasing in data.json without replacing its existing intents or answers.

Run from the repository root with: python expand_questions.py
The first run also creates data.json.bak as a recoverable copy.
"""
import json
import re
import shutil
from pathlib import Path


DATA_FILE = Path(__file__).resolve().with_name("data.json")
BACKUP_FILE = DATA_FILE.with_suffix(DATA_FILE.suffix + ".bak")

# Natural Indonesian wrappers. Each generated phrasing inherits the answer of its
# original intent, so this only broadens how users can ask; it invents no medical facts.
PREFIXES = (
    "saya ingin tahu",
    "saya mau bertanya tentang",
    "boleh jelaskan",
    "tolong jelaskan",
    "bisa bantu saya memahami",
    "mohon informasi tentang",
    "bagaimana informasi mengenai",
    "saya ingin bertanya mengenai",
)
SUFFIXES = (
    "",
    " ya",
    " dong",
    "secara umum",
    "untuk orang awam",
    "apa yang perlu saya ketahui",
)


def normalize(text):
    return " ".join(re.findall(r"\w+", text.casefold(), flags=re.UNICODE))


def main():
    with DATA_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    intents = data.get("intents") if isinstance(data, dict) else None
    if not isinstance(intents, list):
        raise ValueError("data.json harus berisi daftar 'intents'.")

    if not BACKUP_FILE.exists():
        shutil.copy2(DATA_FILE, BACKUP_FILE)

    before = 0
    added = 0
    for intent in intents:
        if not isinstance(intent, dict):
            continue
        patterns = intent.get("patterns")
        if not isinstance(patterns, list):
            continue

        known = {normalize(item) for item in patterns if isinstance(item, str)}
        original_patterns = [
            item.strip() for item in patterns
            if isinstance(item, str) and len(normalize(item)) >= 4
        ]
        before += len(patterns)

        for phrase in original_patterns:
            # Skip phrases already framed as complete requests to avoid clutter.
            normalized = normalize(phrase)
            if not normalized:
                continue
            for prefix in PREFIXES:
                candidate = f"{prefix} {phrase}?"
                key = normalize(candidate)
                if key not in known:
                    patterns.append(candidate)
                    known.add(key)
                    added += 1
            for suffix in SUFFIXES[1:]:
                candidate = f"{phrase.rstrip(' ?!.,')} {suffix.strip()}?"
                key = normalize(candidate)
                if key not in known:
                    patterns.append(candidate)
                    known.add(key)
                    added += 1

    if added == 0:
        print("Tidak ada pertanyaan baru; data.json sudah pernah diperluas atau tidak memiliki pola yang cocok.")
        return

    with DATA_FILE.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")

    after = sum(
        len(intent.get("patterns", []))
        for intent in intents
        if isinstance(intent, dict) and isinstance(intent.get("patterns"), list)
    )
    print(f"Selesai: {added} variasi pertanyaan ditambahkan.")
    print(f"Jumlah pola pertanyaan sekarang: {after} (sebelumnya {before}).")
    print(f"Backup asli disimpan sebagai: {BACKUP_FILE.name}")
    print("Sesudahnya jalankan: python import_data.py")


if __name__ == "__main__":
    main()
