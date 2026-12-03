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
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#087f78">
  <title>Konsultasi Kesehatan | Asisten Virtual</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <style>
    :root {
      color-scheme: light;
      --ink: #153331;
      --muted: #718582;
      --teal: #087f78;
      --teal-dark: #06665f;
      --mint: #e8f6f2;
      --line: #e5eeeb;
      --surface: #ffffff;
      --bg: #f4f8f6;
      --shadow: 0 24px 70px rgba(27, 74, 67, .10);
    }
    * { box-sizing: border-box; }
    body {
      min-height: 100vh;
      margin: 0;
      color: var(--ink);
      background: radial-gradient(ellipse at 10% 5%, #e4f4ef 0, transparent 30%), var(--bg);
      font-family: "DM Sans", sans-serif;
    }
    button, input { font: inherit; }
    button { cursor: pointer; }
    .shell { width: min(1120px, calc(100% - 40px)); margin: 0 auto; }
    .topbar { height: 82px; display: flex; align-items: center; justify-content: space-between; }
    .brand { display: flex; align-items: center; gap: 12px; color: var(--ink); text-decoration: none; }
    .brand-mark { width: 42px; height: 42px; display: grid; place-items: center; border-radius: 14px; color: white; background: var(--teal); box-shadow: 0 8px 18px #087f7830; }
    .brand-mark svg { width: 23px; height: 23px; }
    .brand-name { font-family: Manrope, sans-serif; font-size: 15px; font-weight: 800; letter-spacing: -.3px; }
    .brand-caption { margin-top: 2px; color: var(--muted); font-size: 11px; }
    .secure { display: flex; align-items: center; gap: 7px; color: #63807b; font-size: 12px; }
    .secure svg { width: 16px; height: 16px; color: var(--teal); }
    main { padding: 28px 0 48px; }
    .intro { max-width: 720px; margin: 0 auto 24px; text-align: center; }
    .eyebrow { display: inline-flex; align-items: center; gap: 8px; padding: 7px 12px; border: 1px solid #d5eae4; border-radius: 999px; color: var(--teal-dark); background: #eff9f5; font-size: 11px; font-weight: 700; letter-spacing: .5px; text-transform: uppercase; }
    .pulse { width: 7px; height: 7px; border-radius: 50%; background: #23ad83; box-shadow: 0 0 0 4px #23ad831d; }
    h1 { margin: 15px 0 8px; font-family: Manrope, sans-serif; font-size: clamp(29px, 5vw, 42px); line-height: 1.15; letter-spacing: -1.6px; }
    .intro p { max-width: 570px; margin: 0 auto; color: var(--muted); font-size: 15px; line-height: 1.7; }
    .layout { display: grid; grid-template-columns: minmax(0, 1fr) 270px; gap: 20px; align-items: start; max-width: 1000px; margin: 0 auto; }
    .panel, .side-card { border: 1px solid var(--line); border-radius: 20px; background: var(--surface); box-shadow: var(--shadow); }
    .panel { overflow: hidden; }
    .panel-head { display: flex; align-items: center; gap: 12px; padding: 17px 20px; border-bottom: 1px solid var(--line); }
    .avatar { position: relative; width: 42px; height: 42px; display: grid; place-items: center; flex: 0 0 auto; border-radius: 15px; color: var(--teal); background: var(--mint); }
    .avatar svg { width: 23px; height: 23px; }
    .avatar:after { position: absolute; right: -1px; bottom: -1px; width: 10px; height: 10px; border: 2px solid white; border-radius: 50%; background: #28b787; content: ""; }
    .panel-title { font-family: Manrope, sans-serif; font-size: 14px; font-weight: 800; }
    .panel-subtitle { margin-top: 3px; color: var(--muted); font-size: 12px; }
    .panel-actions { display: flex; gap: 8px; margin-left: auto; }
    .icon-button { width: 35px; height: 35px; display: grid; place-items: center; border: 1px solid var(--line); border-radius: 11px; color: #63807b; background: white; }
    .icon-button:hover { color: var(--teal); background: #f5fbf8; }
    .icon-button svg { width: 16px; height: 16px; }
    .messages { height: 410px; overflow-y: auto; padding: 22px; background: linear-gradient(180deg, #fcfefd, #f8fbf9); scroll-behavior: smooth; }
    .day-label { width: fit-content; margin: 0 auto 20px; padding: 6px 11px; border: 1px solid #e8efed; border-radius: 99px; color: #859894; background: white; font-size: 10px; }
    .message { display: flex; gap: 10px; margin: 0 0 17px; align-items: flex-end; animation: appear .2s ease-out; }
    @keyframes appear { from { opacity: 0; transform: translateY(5px); } to { opacity: 1; transform: translateY(0); } }
    .message.user { justify-content: flex-end; }
    .mini-avatar { width: 28px; height: 28px; display: grid; place-items: center; flex: 0 0 auto; border-radius: 10px; color: var(--teal); background: var(--mint); }
    .mini-avatar svg { width: 16px; height: 16px; }
    .bubble-wrap { max-width: min(78%, 520px); }
    .bubble { padding: 12px 15px; border: 1px solid #e8efed; border-radius: 4px 16px 16px 16px; color: #38514d; background: white; font-size: 13px; line-height: 1.65; white-space: pre-wrap; overflow-wrap: anywhere; box-shadow: 0 3px 10px #183e3608; }
    .user .bubble { border-color: var(--teal); border-radius: 16px 4px 16px 16px; color: white; background: var(--teal); }
    .message-meta { margin: 5px 3px 0; color: #98a7a4; font-size: 10px; }
    .user .message-meta { text-align: right; }
    .typing { display: none; width: fit-content; gap: 4px; padding: 12px 15px; border: 1px solid var(--line); border-radius: 4px 16px 16px 16px; background: white; }
    .typing.show { display: flex; }
    .typing span { width: 6px; height: 6px; border-radius: 50%; background: #8da49f; animation: bounce 1s infinite ease-in-out; }
    .typing span:nth-child(2) { animation-delay: .15s; }.typing span:nth-child(3) { animation-delay: .3s; }
    @keyframes bounce { 0%, 60%, 100% { transform: translateY(0); } 30% { transform: translateY(-4px); } }
    .composer-area { padding: 15px 18px 17px; border-top: 1px solid var(--line); background: white; }
    .suggestions { display: flex; gap: 8px; overflow-x: auto; padding-bottom: 12px; }
    .suggestion { flex: 0 0 auto; padding: 7px 11px; border: 1px solid #dcebe6; border-radius: 99px; color: #54736d; background: #f8fcfa; font-size: 11px; }
    .suggestion:hover { border-color: #9dcfc0; color: var(--teal-dark); background: #eff9f5; }
    .composer { display: flex; align-items: center; gap: 10px; padding: 6px 6px 6px 14px; border: 1px solid #dce7e4; border-radius: 14px; background: #fbfdfc; transition: border-color .2s, box-shadow .2s; }
    .composer:focus-within { border-color: #6bb6a5; box-shadow: 0 0 0 3px #087f7815; }
    .composer input { width: 100%; min-width: 0; padding: 8px 0; border: 0; outline: 0; color: var(--ink); background: transparent; font-size: 13px; }
    .composer input::placeholder { color: #9aa9a6; }
    .send { width: 40px; height: 40px; display: grid; place-items: center; flex: 0 0 auto; border: 0; border-radius: 11px; color: white; background: var(--teal); transition: background .2s, transform .2s; }
    .send:hover { transform: translateY(-1px); background: var(--teal-dark); }
    .send:disabled { cursor: wait; opacity: .6; }
    .send svg { width: 18px; height: 18px; }
    .disclaimer { margin: 11px 2px 0; color: #91a09c; font-size: 10px; line-height: 1.5; text-align: center; }
    .side { display: grid; gap: 14px; }
    .side-card { padding: 18px; box-shadow: 0 10px 30px #1b4a430a; }
    .side-card h2 { margin: 0 0 13px; font-family: Manrope, sans-serif; font-size: 13px; }
    .feature { display: flex; gap: 10px; margin: 12px 0; align-items: flex-start; }
    .feature-icon { width: 31px; height: 31px; display: grid; place-items: center; flex: 0 0 auto; border-radius: 10px; color: var(--teal); background: #eff8f5; }
    .feature-icon svg { width: 16px; height: 16px; }
    .feature strong { display: block; margin: 1px 0 3px; font-size: 11px; }
    .feature span { display: block; color: var(--muted); font-size: 10px; line-height: 1.5; }
    .notice { border-color: #f0e9ce; background: #fffdf6; }
    .notice h2 { display: flex; gap: 7px; align-items: center; color: #755e20; }
    .notice h2 svg { width: 16px; height: 16px; }
    .notice p { margin: 0; color: #817650; font-size: 10px; line-height: 1.65; }
    footer { padding: 0 0 25px; color: #9ba9a6; font-size: 10px; text-align: center; }
    @media (max-width: 800px) { .layout { grid-template-columns: 1fr; max-width: 650px; }.side { grid-template-columns: 1fr 1fr; }.messages { height: min(56vh, 430px); min-height: 310px; } }
    @media (max-width: 520px) { .shell { width: min(100% - 24px, 460px); }.topbar { height: 68px; }.brand-name { font-size: 13px; }.brand-caption { font-size: 10px; }.secure { font-size: 0; }.secure svg { width: 18px; height: 18px; } main { padding-top: 19px; }.intro { margin-bottom: 18px; }.intro p { font-size: 13px; }.panel, .side-card { border-radius: 16px; }.panel-head { padding: 14px; }.messages { padding: 16px 13px; }.composer-area { padding: 12px; }.bubble-wrap { max-width: 84%; }.side { grid-template-columns: 1fr; }.side-card { padding: 15px; } }
    @media (prefers-reduced-motion: reduce) { *, *::before, *::after { scroll-behavior: auto !important; animation-duration: .01ms !important; transition-duration: .01ms !important; } }
  </style>
</head>
<body>
  <header class="topbar shell">
    <a class="brand" href="/" aria-label="Konsultasi Kesehatan, beranda">
      <span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none"><path d="M12 3.5v17M3.5 12h17" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg></span>
      <span><span class="brand-name">Sehat<span style="color:var(--teal)">Sentosa</span></span><span class="brand-caption" style="display:block">Layanan konsultasi virtual</span></span>
    </a>
    <div class="secure"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 3 19 6v5c0 4.7-3 8-7 10-4-2-7-5.3-7-10V6l7-3Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="m9 12 2 2 4-4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>Privasi Anda terlindungi</div>
  </header>

  <main class="shell">
    <section class="intro">
      <span class="eyebrow"><span class="pulse"></span> Asisten virtual siap membantu</span>
      <h1>Konsultasi kesehatan,<br>lebih mudah dan dekat.</h1>
      <p>Ceritakan pertanyaan atau keluhan Anda. Asisten virtual kami membantu memberikan informasi kesehatan awal dengan ramah.</p>
    </section>

    <section class="layout" aria-label="Konsultasi kesehatan">
      <div class="panel">
        <div class="panel-head">
          <span class="avatar" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none"><path d="M12 3.5v17M3.5 12h17" stroke="currentColor" stroke-width="2.8" stroke-linecap="round"/><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="1.5"/></svg></span>
          <div><div class="panel-title">Asisten Kesehatan</div><div class="panel-subtitle"><span class="pulse" style="display:inline-block;margin-right:5px"></span>Online · Balas dalam beberapa saat</div></div>
          <div class="panel-actions">
            <button class="icon-button" id="clear-chat" type="button" title="Mulai percakapan baru" aria-label="Mulai percakapan baru"><svg viewBox="0 0 24 24" fill="none"><path d="M4 7h16M10 11v6m4-6v6M6 7l1 14h10l1-14M9 7V4h6v3" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
          </div>
        </div>
        <div class="messages" id="chat" role="log" aria-live="polite" aria-label="Riwayat percakapan">
          <div class="day-label">Percakapan dimulai</div>
        </div>
        <div class="composer-area">
          <div class="suggestions" aria-label="Pertanyaan yang disarankan">
            <button class="suggestion" type="button">Jadwal dokter</button>
            <button class="suggestion" type="button">Informasi BPJS</button>
            <button class="suggestion" type="button">Tips hidup sehat</button>
            <button class="suggestion" type="button">Saya pusing</button>
          </div>
          <form class="composer" id="form">
            <input id="question" aria-label="Tulis pertanyaan atau keluhan" placeholder="Tulis pertanyaan atau keluhan Anda..." autocomplete="off" required>
            <button class="send" id="send" type="submit" aria-label="Kirim pesan"><svg viewBox="0 0 24 24" fill="none"><path d="m21 3-7.2 18-3.7-7.1L3 10.2 21 3Z" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><path d="m10.1 13.9 4.2-4.2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg></button>
          </form>
          <p class="disclaimer">Informasi dari chatbot bersifat edukatif dan bukan pengganti diagnosis atau konsultasi tenaga medis profesional.</p>
        </div>
      </div>

      <aside class="side">
        <div class="side-card">
          <h2>Yang bisa kami bantu</h2>
          <div class="feature"><span class="feature-icon"><svg viewBox="0 0 24 24" fill="none"><path d="M4 5h16v12H9l-5 4V5Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M8 9h8M8 13h5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg></span><div><strong>Informasi kesehatan</strong><span>Jawaban awal untuk pertanyaan kesehatan umum.</span></div></div>
          <div class="feature"><span class="feature-icon"><svg viewBox="0 0 24 24" fill="none"><rect x="4" y="5" width="16" height="16" rx="2" stroke="currentColor" stroke-width="1.7"/><path d="M8 3v4m8-4v4M4 10h16M8 14h3m-3 3h6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg></span><div><strong>Layanan rumah sakit</strong><span>Jadwal dokter, pendaftaran, biaya, dan informasi BPJS.</span></div></div>
          <div class="feature"><span class="feature-icon"><svg viewBox="0 0 24 24" fill="none"><path d="M12 21s8-4 8-11V5l-8-3-8 3v5c0 7 8 11 8 11Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M9 12h6m-3-3v6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg></span><div><strong>Langkah awal yang aman</strong><span>Kenali kapan perlu menghubungi tenaga kesehatan.</span></div></div>
        </div>
        <div class="side-card notice">
          <h2><svg viewBox="0 0 24 24" fill="none"><path d="M12 3 22 20H2L12 3Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M12 9v5m0 3h.01" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>Jika keadaan darurat</h2>
          <p>Jangan menunggu balasan chatbot. Segera hubungi layanan darurat atau pergi ke IGD terdekat jika Anda mengalami kondisi yang mengancam jiwa.</p>
        </div>
      </aside>
    </section>
  </main>
  <footer class="shell">© 2026 Layanan Virtual RS Sehat Sentosa · Jaga kesehatan, mulai dari sekarang.</footer>

  <script>
    const form = document.getElementById('form');
    const chat = document.getElementById('chat');
    const input = document.getElementById('question');
    const sendButton = document.getElementById('send');

    function addMessage(text, role) {
      const message = document.createElement('div');
      message.className = `message ${role}`;
      if (role === 'assistant') {
        const avatar = document.createElement('span');
        avatar.className = 'mini-avatar';
        avatar.setAttribute('aria-hidden', 'true');
        avatar.textContent = '+';
        message.appendChild(avatar);
      }
      const wrap = document.createElement('div');
      wrap.className = 'bubble-wrap';
      const bubble = document.createElement('div');
      bubble.className = 'bubble';
      // textContent prevents untrusted input or chatbot data from becoming HTML.
      bubble.textContent = text;
      const meta = document.createElement('div');
      meta.className = 'message-meta';
      meta.textContent = role === 'user' ? 'Anda · sekarang' : 'Asisten Kesehatan · sekarang';
      wrap.append(bubble, meta);
      message.appendChild(wrap);
      chat.appendChild(message);
      chat.scrollTop = chat.scrollHeight;
    }

    function showTyping(show) {
      let typing = document.getElementById('typing');
      if (show && !typing) {
        typing = document.createElement('div');
        typing.id = 'typing';
        typing.className = 'message assistant';
        typing.innerHTML = '<span class="mini-avatar" aria-hidden="true">+</span><span class="typing show" aria-label="Asisten sedang mengetik"><span></span><span></span><span></span></span>';
        chat.appendChild(typing);
      } else if (!show && typing) {
        typing.remove();
      }
      chat.scrollTop = chat.scrollHeight;
    }

    async function sendMessage(text) {
      const question = text.trim();
      if (!question || sendButton.disabled) return;
      addMessage(question, 'user');
      input.value = '';
      sendButton.disabled = true;
      showTyping(true);
      try {
        const response = await fetch('/api/chat', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({message: question})
        });
        const data = await response.json();
        showTyping(false);
        addMessage(data.answer || 'Maaf, terjadi kendala. Silakan coba lagi.', 'assistant');
      } catch (error) {
        showTyping(false);
        addMessage('Tidak dapat terhubung ke server. Periksa koneksi Anda lalu coba lagi.', 'assistant');
      } finally {
        sendButton.disabled = false;
        input.focus();
      }
    }

    form.addEventListener('submit', (event) => {
      event.preventDefault();
      sendMessage(input.value);
    });

    document.querySelectorAll('.suggestion').forEach((button) => {
      button.addEventListener('click', () => sendMessage(button.textContent));
    });

    document.getElementById('clear-chat').addEventListener('click', () => {
      chat.replaceChildren();
      const label = document.createElement('div');
      label.className = 'day-label';
      label.textContent = 'Percakapan dimulai';
      chat.appendChild(label);
      input.focus();
    });
  </script>
</body>
</html>"""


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
            "Maaf, saya belum menemukan jawaban yang sesuai. "
            "Silakan konsultasikan keluhan Anda kepada tenaga medis profesional."
        )

        best_answer = None
        best_score = 0
        for item in QnA.query.all():
            score = max(
                fuzz.ratio(question.lower(), item.question.lower()),
                fuzz.token_set_ratio(question.lower(), item.question.lower()),
            )
            if score > best_score:
                best_score = score
                best_answer = item.answer

        if best_answer is not None and best_score >= 60:
            return jsonify({"answer": best_answer, "confidence": best_score})

        return jsonify({"answer": fallback, "confidence": best_score})

    @app.route("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
