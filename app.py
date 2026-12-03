import json
import re
from flask import Flask, jsonify, render_template_string, request
from flask_sqlalchemy import SQLAlchemy
from thefuzz import fuzz

from config import Config


db = SQLAlchemy()


class QnA(db.Model):
    __tablename__ = "qna"

    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.String(500), nullable=False, unique=True)
    answer = db.Column(db.Text, nullable=False)

    def __repr__(self):
        return f"<QnA {self.question}>"


PAGE = r"""<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#087f78"><title>Konsultasi Kesehatan | Asisten Virtual</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
:root{--ink:#153331;--muted:#718582;--teal:#087f78;--dark:#06665f;--mint:#e8f6f2;--line:#e5eeeb;--bg:#f4f8f6}*{box-sizing:border-box}body{min-height:100vh;margin:0;color:var(--ink);background:radial-gradient(ellipse at 10% 5%,#e4f4ef 0,transparent 30%),var(--bg);font-family:'DM Sans',sans-serif}button,input{font:inherit}button{cursor:pointer}.shell{width:min(1120px,calc(100% - 32px));margin:auto}.topbar{height:76px;display:flex;align-items:center;justify-content:space-between}.brand{display:flex;align-items:center;gap:12px;color:var(--ink);text-decoration:none}.mark{width:42px;height:42px;display:grid;place-items:center;border-radius:14px;color:#fff;background:var(--teal);font-size:25px;font-weight:700}.brand strong{font-family:Manrope,sans-serif}.caption{display:block;color:var(--muted);font-size:11px}.secure{color:var(--teal);font-size:12px}.intro{max-width:720px;margin:24px auto;text-align:center}.pill{display:inline-block;padding:7px 12px;border:1px solid #d5eae4;border-radius:99px;color:var(--dark);background:#eff9f5;font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.5px}h1{margin:15px 0 8px;font:800 clamp(29px,5vw,42px)/1.15 Manrope,sans-serif;letter-spacing:-1.5px}.intro p{max-width:570px;margin:auto;color:var(--muted);font-size:14px;line-height:1.7}.layout{display:grid;grid-template-columns:minmax(0,1fr) 270px;gap:18px;max-width:1000px;margin:0 auto 34px}.panel,.card{border:1px solid var(--line);border-radius:19px;background:#fff;box-shadow:0 18px 55px #1b4a4310}.panel{overflow:hidden}.head{display:flex;align-items:center;gap:12px;padding:16px 19px;border-bottom:1px solid var(--line)}.avatar{width:42px;height:42px;display:grid;place-items:center;border-radius:14px;color:var(--teal);background:var(--mint);font-size:22px;font-weight:700}.head strong{font:800 14px Manrope,sans-serif}.head small{display:block;margin-top:3px;color:var(--muted);font-size:11px}.online{margin-left:auto;color:#27876f;font-size:11px}.messages{height:410px;overflow:auto;padding:21px;background:#f9fcfa;scroll-behavior:smooth}.day{width:max-content;margin:0 auto 20px;padding:6px 11px;border:1px solid var(--line);border-radius:99px;background:white;color:#859894;font-size:10px}.message{display:flex;gap:9px;align-items:flex-end;margin-bottom:15px}.message.user{justify-content:flex-end}.bot-icon{width:27px;height:27px;display:grid;place-items:center;flex:none;border-radius:9px;color:var(--teal);background:var(--mint)}.wrap{max-width:min(82%,540px)}.bubble{padding:12px 15px;border:1px solid #e8efed;border-radius:4px 15px 15px 15px;background:#fff;color:#38514d;font-size:13px;line-height:1.65;white-space:pre-wrap;overflow-wrap:anywhere}.user .bubble{border-color:var(--teal);border-radius:15px 4px 15px 15px;background:var(--teal);color:white}.meta{margin:5px 3px 0;color:#98a7a4;font-size:10px}.user .meta{text-align:right}.compose-area{padding:14px 17px 16px;border-top:1px solid var(--line)}.suggestions{display:flex;gap:7px;overflow:auto;padding-bottom:11px}.suggestion{flex:none;padding:7px 11px;border:1px solid #dcebe6;border-radius:99px;background:#f8fcfa;color:#54736d;font-size:11px}.suggestion:hover{color:var(--dark);background:var(--mint)}form{display:flex;gap:9px;align-items:center;padding:6px 6px 6px 13px;border:1px solid #dce7e4;border-radius:14px;background:#fbfdfc}form:focus-within{border-color:#6bb6a5;box-shadow:0 0 0 3px #087f7815}input{width:100%;min-width:0;padding:8px 0;border:0;outline:0;background:transparent;font-size:13px}.send{width:40px;height:40px;flex:none;border:0;border-radius:11px;background:var(--teal);color:#fff;font-size:20px}.send:disabled{opacity:.6}.disclaimer{margin:10px 0 0;color:#91a09c;font-size:10px;line-height:1.5;text-align:center}.side{display:grid;gap:13px;align-content:start}.card{padding:17px;box-shadow:0 10px 30px #1b4a430a}.card h2{margin:0 0 12px;font:800 13px Manrope,sans-serif}.feature{margin:12px 0;color:#54736d;font-size:11px;line-height:1.55}.feature b{display:block;margin-bottom:2px;color:var(--ink)}.notice{border-color:#f0e9ce;background:#fffdf6}.notice h2,.notice p{color:#755e20}.notice p{margin:0;font-size:10px;line-height:1.65}footer{padding:0 0 22px;color:#9ba9a6;font-size:10px;text-align:center}@media(max-width:800px){.layout{grid-template-columns:1fr;max-width:650px}.side{grid-template-columns:1fr 1fr}.messages{height:min(56vh,430px);min-height:310px}}@media(max-width:520px){.shell{width:calc(100% - 24px)}.topbar{height:66px}.secure{font-size:0}.secure:after{content:'Privat';font-size:11px}.intro{margin:18px auto}.panel,.card{border-radius:15px}.head{padding:13px}.messages{padding:15px 12px}.compose-area{padding:12px}.side{grid-template-columns:1fr}}
</style></head>
<body><header class="topbar shell"><a class="brand" href="/"><span class="mark">+</span><span><strong>Sehat<span style="color:var(--teal)">Sentosa</span></strong><span class="caption">Layanan konsultasi virtual</span></span></a><span class="secure">◆ Privasi Anda terlindungi</span></header>
<main class="shell"><section class="intro"><span class="pill">● Asisten virtual siap membantu</span><h1>Konsultasi kesehatan,<br>lebih mudah dan dekat.</h1><p>Ceritakan pertanyaan atau keluhan Anda. Asisten virtual membantu memberikan informasi kesehatan awal dengan ramah.</p></section>
<section class="layout"><div class="panel"><div class="head"><span class="avatar">+</span><div><strong>Asisten Kesehatan</strong><small>Online · Siap membantu Anda</small></div><span class="online">● Online</span></div><div class="messages" id="chat" role="log" aria-live="polite"><div class="day">Percakapan dimulai</div></div><div class="compose-area"><div class="suggestions"><button class="suggestion" type="button">Jadwal dokter</button><button class="suggestion" type="button">Informasi BPJS</button><button class="suggestion" type="button">Tips hidup sehat</button><button class="suggestion" type="button">Saya pusing</button></div><form id="form"><input id="question" aria-label="Tulis pertanyaan atau keluhan" placeholder="Tulis pertanyaan atau keluhan Anda..." autocomplete="off" required><button class="send" id="send" type="submit" aria-label="Kirim">➤</button></form><p class="disclaimer">Informasi bersifat edukatif dan bukan pengganti diagnosis tenaga medis profesional.</p></div></div>
<aside class="side"><div class="card"><h2>Yang bisa kami bantu</h2><div class="feature"><b>Informasi kesehatan</b>Jawaban awal untuk pertanyaan kesehatan umum.</div><div class="feature"><b>Layanan rumah sakit</b>Jadwal dokter, pendaftaran, biaya, dan informasi BPJS.</div><div class="feature"><b>Langkah awal yang aman</b>Kenali kapan perlu menghubungi tenaga kesehatan.</div></div><div class="card notice"><h2>Jika keadaan darurat</h2><p>Jangan menunggu balasan chatbot. Segera hubungi layanan darurat atau pergi ke IGD terdekat untuk kondisi yang mengancam jiwa.</p></div></aside></section></main><footer class="shell">© 2026 Layanan Virtual RS Sehat Sentosa · Jaga kesehatan, mulai dari sekarang.</footer>
<script>
const form=document.getElementById('form'),chat=document.getElementById('chat'),input=document.getElementById('question'),send=document.getElementById('send');
function addMessage(text,role){const row=document.createElement('div');row.className='message '+role;if(role==='assistant'){const icon=document.createElement('span');icon.className='bot-icon';icon.textContent='+';row.appendChild(icon)}const wrap=document.createElement('div');wrap.className='wrap';const bubble=document.createElement('div');bubble.className='bubble';bubble.textContent=text;const meta=document.createElement('div');meta.className='meta';meta.textContent=role==='user'?'Anda · sekarang':'Asisten Kesehatan · sekarang';wrap.append(bubble,meta);row.appendChild(wrap);chat.appendChild(row);chat.scrollTop=chat.scrollHeight}
async function sendMessage(text){const question=text.trim();if(!question||send.disabled)return;addMessage(question,'user');input.value='';send.disabled=true;const wait=document.createElement('div');wait.className='message assistant';wait.id='waiting';wait.innerHTML='<span class="bot-icon">+</span><span class="bubble">Sedang menyiapkan jawaban…</span>';chat.appendChild(wait);chat.scrollTop=chat.scrollHeight;try{const response=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:question})});const data=await response.json();addMessage(data.answer||'Maaf, terjadi kendala. Silakan coba lagi.','assistant')}catch(error){addMessage('Tidak dapat terhubung ke server. Periksa koneksi Anda lalu coba lagi.','assistant')}finally{document.getElementById('waiting')?.remove();send.disabled=false;input.focus()}}
form.addEventListener('submit',event=>{event.preventDefault();sendMessage(input.value)});document.querySelectorAll('.suggestion').forEach(button=>button.addEventListener('click',()=>sendMessage(button.textContent)));
</script></body></html>"""


def normalize_text(value):
    """Normalize punctuation/spacing to compare Indonesian phrases consistently."""
    value = str(value or "").casefold()
    return " ".join(re.findall(r"[\w]+", value, flags=re.UNICODE))


def similarity(question, candidate):
    query = normalize_text(question)
    target = normalize_text(candidate)
    if not query or not target:
        return 0
    if query == target:
        return 100

    query_tokens = set(query.split())
    target_tokens = set(target.split())
    # Avoid fuzzy matches on one-letter or otherwise very short inputs, except exact matches.
    if len(query) < 3:
        return 0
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


def choose_answer(raw_answer):
    """Support both legacy plain text and imported JSON arrays of answer variants."""
    try:
        value = json.loads(raw_answer)
    except (TypeError, json.JSONDecodeError):
        return raw_answer

    if isinstance(value, list):
        options = [str(option).strip() for option in value if option is not None and str(option).strip()]
        if options:
            import random
            return random.choice(options)
    return raw_answer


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

        records = QnA.query.all()
        ranked = []
        for item in records:
            score = similarity(question, item.question)
            if score:
                ranked.append((score, item))
        ranked.sort(key=lambda result: result[0], reverse=True)

        if ranked:
            best_score, best_item = ranked[0]
            # Exact short patterns such as "1" or "p" still work, but short fuzzy guesses do not.
            threshold = 100 if len(normalize_text(question)) < 3 else 55
            if best_score >= threshold:
                return jsonify({
                    "answer": choose_answer(best_item.answer),
                    "confidence": best_score,
                    "matched_question": best_item.question,
                })

        return jsonify({"answer": fallback, "confidence": ranked[0][0] if ranked else 0})

    @app.route("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
