import json
import random
import re
from pathlib import Path

from flask import Flask, jsonify, render_template_string, request
from flask_sqlalchemy import SQLAlchemy
from thefuzz import fuzz

from config import Config


db = SQLAlchemy()
BASE_DIR = Path(__file__).resolve().parent
GENERATED_DATA_FILE = BASE_DIR / "data_ribuan.json"


class QnA(db.Model):
    __tablename__ = "qna"

    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.String(500), nullable=False, unique=True)
    answer = db.Column(db.Text, nullable=False)

    def __repr__(self):
        return f"<QnA {self.question}>"


PAGE = r"""<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#087f78"><title>Konsultasi Kesehatan | Asisten Virtual</title>
<style>
:root{--ink:#153331;--muted:#718582;--teal:#087f78;--line:#e5eeeb;--bg:#f4f8f6}*{box-sizing:border-box}body{margin:0;min-height:100vh;background:radial-gradient(ellipse at 10% 5%,#e4f4ef,transparent 30%),var(--bg);color:var(--ink);font:15px Arial,sans-serif}.shell{width:min(1000px,calc(100% - 32px));margin:auto}.top{height:76px;display:flex;align-items:center;justify-content:space-between}.brand{font-size:17px;font-weight:bold}.brand b{color:var(--teal)}.status{color:var(--teal);font-size:12px}.intro{text-align:center;margin:26px auto 22px}.intro h1{font-size:clamp(28px,5vw,40px);margin:10px 0}.intro p{max-width:620px;margin:auto;color:var(--muted);line-height:1.6}.layout{display:grid;grid-template-columns:minmax(0,1fr) 260px;gap:18px;margin-bottom:32px}.panel,.card{border:1px solid var(--line);border-radius:18px;background:#fff;box-shadow:0 15px 40px #1b4a4310}.panel{overflow:hidden}.head{padding:16px 19px;border-bottom:1px solid var(--line);font-weight:bold}.head small{display:block;color:var(--muted);font-weight:normal;margin-top:5px}.messages{height:440px;overflow:auto;padding:20px;background:#f9fcfa}.msg{display:flex;margin:0 0 16px}.msg.user{justify-content:flex-end}.bubble{max-width:85%;padding:12px 15px;border:1px solid var(--line);border-radius:4px 15px 15px 15px;background:white;line-height:1.65;white-space:pre-wrap;overflow-wrap:anywhere}.user .bubble{border-color:var(--teal);border-radius:15px 4px 15px 15px;background:var(--teal);color:white}.meta{margin:5px 3px;color:#98a7a4;font-size:10px}.user .meta{text-align:right}.compose{padding:14px 16px;border-top:1px solid var(--line)}.chips{display:flex;gap:7px;overflow:auto;padding-bottom:10px}.chip{white-space:nowrap;padding:7px 10px;border:1px solid #dcebe6;border-radius:20px;background:#f8fcfa;color:#54736d;cursor:pointer;font-size:12px}.form{display:flex;gap:8px;padding:6px 6px 6px 13px;border:1px solid #dce7e4;border-radius:13px}.form:focus-within{border-color:#6bb6a5}input{flex:1;min-width:0;border:0;outline:0;padding:9px;background:transparent}.send{border:0;border-radius:10px;background:var(--teal);color:white;padding:0 17px;font-size:18px}.send:disabled{opacity:.6}.note{text-align:center;color:#91a09c;font-size:10px;line-height:1.5}.side{display:grid;gap:13px;align-content:start}.card{padding:17px}.card h2{margin:0 0 12px;font-size:14px}.card p{margin:8px 0;color:var(--muted);font-size:12px;line-height:1.6}.alert{background:#fffdf6;border-color:#f0e9ce}.alert h2{color:#755e20}.alert p{color:#817650}footer{text-align:center;color:#9ba9a6;font-size:10px;padding-bottom:22px}@media(max-width:760px){.layout{grid-template-columns:1fr}.side{grid-template-columns:1fr 1fr}.messages{height:min(55vh,440px);min-height:300px}}@media(max-width:520px){.shell{width:calc(100% - 22px)}.top{height:64px}.side{grid-template-columns:1fr}.messages{padding:14px}.bubble{max-width:90%}}
</style></head>
<body><header class="top shell"><div class="brand">✚ Sehat<b>Sentosa</b></div><div class="status">● Asisten virtual online</div></header>
<main class="shell"><section class="intro"><span>LAYANAN KONSULTASI VIRTUAL</span><h1>Konsultasi kesehatan,<br>lebih mudah dan dekat.</h1><p>Ceritakan pertanyaan atau keluhan Anda. Asisten virtual membantu memberikan informasi kesehatan awal dengan ramah.</p></section>
<section class="layout"><div class="panel"><div class="head">Asisten Kesehatan<small>Online · Siap membantu Anda</small></div><div class="messages" id="chat" role="log" aria-live="polite"><div class="meta" style="text-align:center">Percakapan dimulai</div></div><div class="compose"><div class="chips"><button class="chip" type="button">Jadwal dokter</button><button class="chip" type="button">Informasi BPJS</button><button class="chip" type="button">Tips hidup sehat</button><button class="chip" type="button">Saya pusing</button></div><form class="form" id="form"><input id="question" placeholder="Tulis pertanyaan atau keluhan Anda..." aria-label="Pertanyaan" autocomplete="off" required><button class="send" id="send" aria-label="Kirim">➤</button></form><p class="note">Informasi bersifat edukatif dan bukan pengganti konsultasi tenaga medis profesional.</p></div></div>
<aside class="side"><div class="card"><h2>Yang bisa kami bantu</h2><p><b>Informasi kesehatan</b><br>Jawaban awal untuk pertanyaan kesehatan umum.</p><p><b>Layanan rumah sakit</b><br>Jadwal dokter, pendaftaran, biaya, dan BPJS.</p><p><b>Langkah awal yang aman</b><br>Kapan perlu menghubungi tenaga kesehatan.</p></div><div class="card alert"><h2>Jika keadaan darurat</h2><p>Jangan menunggu balasan chatbot. Segera hubungi layanan darurat setempat atau pergi ke IGD terdekat.</p></div></aside></section></main><footer class="shell">Informasi ini tidak menggantikan diagnosis atau saran tenaga kesehatan.</footer>
<script>
const form=document.getElementById('form'),chat=document.getElementById('chat'),input=document.getElementById('question'),send=document.getElementById('send');
function addMessage(text,role){const row=document.createElement('div');row.className='msg '+role;const wrap=document.createElement('div');const bubble=document.createElement('div');bubble.className='bubble';bubble.textContent=text;const meta=document.createElement('div');meta.className='meta';meta.textContent=role==='user'?'Anda · sekarang':'Asisten Kesehatan · sekarang';wrap.append(bubble,meta);row.appendChild(wrap);chat.appendChild(row);chat.scrollTop=chat.scrollHeight}
async function sendMessage(text){const q=text.trim();if(!q||send.disabled)return;addMessage(q,'user');input.value='';send.disabled=true;const wait=document.createElement('div');wait.className='meta';wait.id='wait';wait.textContent='Asisten sedang menyiapkan jawaban…';chat.appendChild(wait);try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:q})});const d=await r.json();addMessage(d.answer||'Maaf, terjadi kendala. Silakan coba lagi.','assistant')}catch(e){addMessage('Tidak dapat terhubung ke server. Periksa koneksi lalu coba lagi.','assistant')}finally{document.getElementById('wait')?.remove();send.disabled=false;input.focus()}}
form.addEventListener('submit',e=>{e.preventDefault();sendMessage(input.value)});document.querySelectorAll('.chip').forEach(b=>b.addEventListener('click',()=>sendMessage(b.textContent)));
</script></body></html>"""


SECTION_LABELS = {
    "disclaimer": "Catatan penting",
    "summary": "Ringkasan",
    "informational_content": "Informasi",
    "common_symptoms": "Gejala umum",
    "potential_causes": "Kemungkinan faktor penyebab",
    "lifestyle_management": "Perawatan umum",
    "when_to_see_a_doctor": "Kapan perlu ke dokter",
    "source": "Sumber",
    "call_to_action": "Langkah selanjutnya",
    "definition": "Pengertian",
    "types_of_cholesterol": "Jenis kolesterol",
    "risk_factors": "Faktor risiko",
    "common_types": "Jenis yang umum",
    "potential_triggers": "Kemungkinan pemicu",
    "general_management": "Penanganan umum",
}


def normalize_text(value):
    value = str(value or "").casefold()
    return " ".join(re.findall(r"[\w]+", value, flags=re.UNICODE))


def similarity(question, candidate):
    query = normalize_text(question)
    target = normalize_text(candidate)
    if not query or not target:
        return 0
    if query == target:
        return 100
    if len(query) < 3:
        return 0
    query_tokens = set(query.split())
    target_tokens = set(target.split())
    overlap = len(query_tokens & target_tokens) / max(len(query_tokens), 1)
    score = max(
        fuzz.ratio(query, target),
        fuzz.token_set_ratio(query, target),
        round(fuzz.partial_ratio(query, target) * 0.88),
        round(overlap * 100),
    )
    if query in target or target in query:
        score = max(score, 88)
    return score


def _render_value(value, depth=0):
    """Render nested JSON response data into readable plain text."""
    if value is None:
        return ""
    if isinstance(value, str):
        text = value.strip()
        # Remove common Markdown emphasis markers because the frontend renders text safely.
        text = text.replace("**", "").replace("__", "")
        return text
    if isinstance(value, list):
        rendered = []
        for item in value:
            text = _render_value(item, depth + 1)
            if text:
                rendered.append(f"• {text}")
        return "\n".join(rendered)
    if isinstance(value, dict):
        sections = []
        for key, item in value.items():
            text = _render_value(item, depth + 1)
            if not text:
                continue
            label = SECTION_LABELS.get(key, str(key).replace("_", " ").capitalize())
            sections.append(f"{label}:\n{text}")
        return "\n\n".join(sections)
    return str(value)


def format_answer(raw_answer):
    """Handle plain text, JSON answer objects, and JSON arrays of variants."""
    value = raw_answer
    if isinstance(raw_answer, str):
        try:
            value = json.loads(raw_answer)
        except (TypeError, json.JSONDecodeError):
            return _render_value(raw_answer)

    if isinstance(value, list):
        options = [option for option in value if option not in (None, "")]
        if not options:
            return "Maaf, jawaban untuk pertanyaan ini belum tersedia."
        value = random.choice(options)

    # Some imported files store the serialized JSON object inside an answer string.
    if isinstance(value, str):
        try:
            nested = json.loads(value)
            if isinstance(nested, (dict, list)):
                value = nested
        except json.JSONDecodeError:
            pass

    return _render_value(value) or "Maaf, jawaban untuk pertanyaan ini belum tersedia."


def load_generated_records():
    """Use data_ribuan.json directly when present; otherwise use imported DB rows."""
    if not GENERATED_DATA_FILE.is_file():
        return None
    try:
        with GENERATED_DATA_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError):
        return None

    if isinstance(data, dict):
        data = data.get("intents", [])
    if not isinstance(data, list):
        return None

    rows = []
    for record in data:
        if not isinstance(record, dict):
            continue
        question = record.get("question")
        answer = record.get("answer")
        if isinstance(question, str) and question.strip() and answer not in (None, ""):
            rows.append((question.strip(), answer))
    return rows


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)

    with app.app_context():
        db.create_all()

    @app.route("/")
    def index():
        return render_template_string(PAGE)

    @app.route("/api/chat", methods=["POST"])
    def chat():
        payload = request.get_json(silent=True) or {}
        question = str(payload.get("message") or payload.get("question") or "").strip()
        if not question:
            return jsonify({"answer": "Silakan masukkan pertanyaan Anda."}), 400

        fallback = (
            "Maaf, saya belum menemukan jawaban yang cukup sesuai. Coba tanyakan dengan kalimat lain, "
            "misalnya: jadwal dokter, informasi BPJS, biaya konsultasi, atau tips hidup sehat. "
            "Untuk keluhan medis, konsultasikan langsung dengan tenaga kesehatan profesional."
        )

        generated_rows = load_generated_records()
        if generated_rows is not None:
            candidates = generated_rows
            source = "data_ribuan.json"
        else:
            candidates = [(row.question, row.answer) for row in QnA.query.all()]
            source = "database (hasil import_data.py)"

        ranked = []
        for candidate_question, answer in candidates:
            score = similarity(question, candidate_question)
            if score:
                ranked.append((score, candidate_question, answer))
        ranked.sort(key=lambda result: result[0], reverse=True)

        if ranked:
            best_score, matched_question, raw_answer = ranked[0]
            threshold = 100 if len(normalize_text(question)) < 3 else 55
            if best_score >= threshold:
                return jsonify({
                    "answer": format_answer(raw_answer),
                    "confidence": best_score,
                    "matched_question": matched_question,
                    "source": source,
                })

        return jsonify({"answer": fallback, "confidence": ranked[0][0] if ranked else 0})

    @app.route("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
