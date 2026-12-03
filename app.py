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


PAGE = """<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Chatbot Konsultasi Kesehatan</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 720px; margin: 40px auto; padding: 0 16px; }
    .chat { border: 1px solid #ccc; min-height: 240px; padding: 16px; border-radius: 8px; }
    form { display: flex; gap: 8px; margin-top: 16px; }
    input { flex: 1; padding: 10px; }
    button { padding: 10px 16px; }
  </style>
</head>
<body>
  <h1>Chatbot Konsultasi Kesehatan</h1>
  <div class="chat" id="chat"></div>
  <form id="form">
    <input id="question" aria-label="Pertanyaan" placeholder="Tulis keluhan atau pertanyaan..." required>
    <button type="submit">Kirim</button>
  </form>
  <script>
    const form = document.getElementById('form');
    const chat = document.getElementById('chat');
    form.addEventListener('submit', async (event) => {
      event.preventEvent = true;
      event.preventDefault();
      const input = document.getElementById('question');
      const question = input.value.trim();
      if (!question) return;
      chat.insertAdjacentHTML('beforeend', `<p><b>Anda:</b> ${question.replaceAll('<', '&lt;')}</p>`);
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({message: question})
      });
      const data = await response.json();
      chat.insertAdjacentHTML('beforeend', `<p><b>Chatbot:</b> ${data.answer}</p>`);
      input.value = '';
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
