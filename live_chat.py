"""Human-staffed live chat routes for the Flask application.

Register with register_live_chat(app, db). Admin access requires environment
variables ADMIN_USERNAME, ADMIN_PASSWORD_HASH, and a strong SECRET_KEY.
"""
from datetime import datetime, timezone
from functools import wraps
import os
import secrets

from flask import (
    Blueprint,
    abort,
    jsonify,
    redirect,
    render_template_string,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash


LIVE_CHAT_PAGE = r"""<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Live Chat — SehatSentosa</title>
<style>
:root{font-family:Arial,sans-serif;color:#153331;background:#f4f8f6}*{box-sizing:border-box}body{margin:0}.wrap{max-width:760px;margin:32px auto;padding:0 14px}.card{background:white;border:1px solid #e1ece8;border-radius:16px;box-shadow:0 12px 35px #15333112;overflow:hidden}.head{padding:18px 20px;background:#087f78;color:white}.head h1{font-size:20px;margin:0 0 6px}.head p{font-size:13px;margin:0;opacity:.9}.notice{padding:12px 18px;background:#fff9e8;color:#725b1a;font-size:13px;line-height:1.5}.messages{height:55vh;min-height:320px;max-height:580px;overflow:auto;padding:16px;background:#f9fcfa}.msg{margin:10px 0;display:flex}.msg.customer{justify-content:flex-end}.bubble{max-width:85%;padding:11px 13px;border:1px solid #dfebe7;border-radius:14px 14px 14px 3px;white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.5}.customer .bubble{background:#087f78;color:white;border-color:#087f78;border-radius:14px 14px 3px 14px}.meta{font-size:11px;color:#718582;margin-top:4px}.customer .meta{text-align:right}.compose{display:flex;gap:8px;padding:12px;border-top:1px solid #e5eeeb}.compose textarea{flex:1;resize:vertical;min-height:46px;max-height:120px;padding:12px;border:1px solid #ceded9;border-radius:10px;font:inherit}.compose button,.primary{border:0;border-radius:10px;background:#087f78;color:white;padding:0 18px;font-weight:bold;cursor:pointer}.compose button:disabled{opacity:.5}.foot{font-size:12px;color:#718582;padding:12px 16px}.login{max-width:420px;margin:8vh auto;padding:24px}.login label{display:block;font-size:13px;margin:12px 0 5px}.login input{width:100%;padding:11px;border:1px solid #ceded9;border-radius:8px}.login button{height:42px;width:100%;margin-top:16px}.error{color:#a32222;font-size:13px}.admin-layout{display:grid;grid-template-columns:230px 1fr;min-height:540px}.conversations{border-right:1px solid #e5eeeb;overflow:auto}.conversation{display:block;width:100%;padding:13px;text-align:left;background:white;border:0;border-bottom:1px solid #e5eeeb;cursor:pointer}.conversation.active{background:#e8f6f2}.conversation small{display:block;color:#718582;margin-top:5px}.admin-chat{display:flex;flex-direction:column;min-width:0}.admin-chat .messages{flex:1;height:420px}.toolbar{display:flex;justify-content:space-between;align-items:center;padding:12px 16px;border-bottom:1px solid #e5eeeb}.toolbar a{color:#087f78}.empty{padding:20px;color:#718582}@media(max-width:600px){.admin-layout{grid-template-columns:1fr}.conversations{max-height:180px;border-right:0;border-bottom:1px solid #e5eeeb}.admin-chat .messages{height:45vh;min-height:260px}}
</style></head><body><main class="wrap"><section class="card"><header class="head"><h1>Live Chat SehatSentosa</h1><p id="status">Menghubungkan ke Customer Service…</p></header><div class="notice">Pesan Anda akan dibaca oleh petugas manusia. Jangan kirim kata sandi, nomor kartu, atau informasi medis yang tidak diperlukan. Untuk keadaan darurat, segera hubungi layanan darurat atau pergi ke IGD.</div><div class="messages" id="messages" aria-live="polite"></div><form class="compose" id="form"><textarea id="text" maxlength="4000" placeholder="Tulis pesan untuk Customer Service…" required></textarea><button id="send" type="submit">Kirim</button></form><div class="foot">Balasan akan muncul otomatis saat petugas merespons. Waktu respons bergantung pada jam operasional.</div></section></main>
<script>
const list=document.getElementById('messages'),statusEl=document.getElementById('status'),form=document.getElementById('form'),text=document.getElementById('text'),send=document.getElementById('send');let after=0,conversationId=null;
function addMessage(m){if(document.querySelector('[data-id="'+m.id+'"]'))return;const row=document.createElement('div');row.className='msg '+(m.sender==='customer'?'customer':'');row.dataset.id=m.id;const box=document.createElement('div'),bubble=document.createElement('div'),meta=document.createElement('div');bubble.className='bubble';bubble.textContent=m.text;meta.className='meta';meta.textContent=(m.sender==='admin'?'Customer Service':'Anda')+' · '+new Date(m.created_at).toLocaleString('id-ID');box.append(bubble,meta);row.append(box);list.append(row);list.scrollTop=list.scrollHeight;after=Math.max(after,m.id)}
async function poll(){if(!conversationId)return;try{const r=await fetch('/api/live-chat/messages?after='+after);if(!r.ok)throw Error();const d=await r.json();d.messages.forEach(addMessage);statusEl.textContent=d.status==='closed'?'Percakapan ditutup oleh Customer Service.':'Percakapan aktif · menunggu balasan petugas';}catch(e){statusEl.textContent='Koneksi terputus sementara. Mencoba kembali…'}}
async function init(){try{const r=await fetch('/api/live-chat/conversations',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({})});const d=await r.json();if(!r.ok)throw Error(d.error||'Tidak dapat memulai chat');conversationId=d.id;statusEl.textContent='Terhubung · pesan Anda akan dijawab oleh petugas manusia';await poll();setInterval(poll,2500)}catch(e){statusEl.textContent=e.message;send.disabled=true}}
form.addEventListener('submit',async e=>{e.preventDefault();const message=text.value.trim();if(!message||send.disabled)return;send.disabled=true;try{const r=await fetch('/api/live-chat/messages',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:message})});const d=await r.json();if(!r.ok)throw Error(d.error||'Pesan gagal dikirim');text.value='';await poll()}catch(e){alert(e.message)}finally{send.disabled=false;text.focus()}});init();
</script></body></html>"""

ADMIN_PAGE = r"""<!doctype html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Admin Live Chat</title><style>body{font:15px Arial,sans-serif;background:#f4f8f6;color:#153331;margin:0}.wrap{max-width:1100px;margin:28px auto;padding:0 14px}.card{background:white;border:1px solid #e1ece8;border-radius:15px;overflow:hidden}.top{padding:16px 20px;background:#087f78;color:white;display:flex;justify-content:space-between}.top a{color:white}.admin-layout{display:grid;grid-template-columns:250px 1fr;min-height:550px}.conversations{border-right:1px solid #e5eeeb;overflow:auto}.conversation{display:block;width:100%;padding:13px;text-align:left;background:white;border:0;border-bottom:1px solid #e5eeeb;cursor:pointer}.conversation.active{background:#e8f6f2}.conversation small{display:block;color:#718582;margin-top:5px}.chat{display:flex;flex-direction:column;min-width:0}.toolbar{display:flex;justify-content:space-between;align-items:center;padding:12px 16px;border-bottom:1px solid #e5eeeb}.messages{height:430px;overflow:auto;padding:15px;background:#f9fcfa}.msg{margin:10px 0;display:flex}.msg.customer{justify-content:flex-end}.bubble{max-width:85%;padding:11px 13px;border:1px solid #dfebe7;border-radius:14px 14px 14px 3px;white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.5}.customer .bubble{background:#087f78;color:white;border-color:#087f78;border-radius:14px 14px 3px 14px}.meta{font-size:11px;color:#718582;margin-top:4px}.customer .meta{text-align:right}.compose{display:flex;gap:8px;padding:12px;border-top:1px solid #e5eeeb}.compose textarea{flex:1;resize:vertical;min-height:46px;padding:11px;border:1px solid #ceded9;border-radius:9px;font:inherit}.compose button,.primary{border:0;border-radius:9px;background:#087f78;color:white;padding:0 16px;cursor:pointer}.empty{padding:20px;color:#718582}.login{max-width:400px;margin:8vh auto;padding:24px}.login label{display:block;margin:12px 0 5px}.login input{width:100%;padding:11px;border:1px solid #ceded9;border-radius:8px;box-sizing:border-box}.login button{height:42px;width:100%;margin-top:16px}.error{color:#a32222}@media(max-width:650px){.admin-layout{grid-template-columns:1fr}.conversations{max-height:190px;border-right:0;border-bottom:1px solid #e5eeeb}.messages{height:40vh}}</style></head><body><main class="wrap"><section class="card"><header class="top"><b>Panel Customer Service — Live Chat</b><a href="/admin/live-chat/logout">Keluar</a></header><div class="admin-layout"><nav class="conversations" id="conversations"></nav><section class="chat"><div class="toolbar"><b id="selected">Pilih percakapan</b><button id="close" class="primary" disabled>Tutup percakapan</button></div><div class="messages" id="messages"><div class="empty">Pilih percakapan untuk melihat pesan.</div></div><form class="compose" id="form"><textarea id="text" maxlength="4000" placeholder="Balas sebagai Customer Service…" required></textarea><button id="send" class="primary" type="submit" disabled>Kirim balasan</button></form></section></div></section></main><script>
const nav=document.getElementById('conversations'),list=document.getElementById('messages'),form=document.getElementById('form'),text=document.getElementById('text'),send=document.getElementById('send'),closeBtn=document.getElementById('close'),selected=document.getElementById('selected');let active=null,after=0,items=[];
function showMessage(m){if(document.querySelector('[data-id="'+m.id+'"]'))return;const row=document.createElement('div');row.className='msg '+(m.sender==='customer'?'customer':'');row.dataset.id=m.id;const box=document.createElement('div'),bubble=document.createElement('div'),meta=document.createElement('div');bubble.className='bubble';bubble.textContent=m.text;meta.className='meta';meta.textContent=(m.sender==='admin'?'Admin':'Pengunjung')+' · '+new Date(m.created_at).toLocaleString('id-ID');box.append(bubble,meta);row.append(box);list.append(row);list.scrollTop=list.scrollHeight;after=Math.max(after,m.id)}
function drawNav(){nav.replaceChildren();if(!items.length){nav.innerHTML='<div class="empty">Belum ada percakapan masuk.</div>';return}items.forEach(c=>{const b=document.createElement('button');b.className='conversation'+(c.id===active?' active':'');const title=document.createElement('b'),small=document.createElement('small');title.textContent=c.name||'Pengunjung';small.textContent=(c.status==='open'?'Aktif':'Ditutup')+' · '+new Date(c.updated_at).toLocaleString('id-ID');b.append(title,small);b.onclick=()=>openConversation(c);nav.append(b)})}
async function refresh(){try{const r=await fetch('/api/admin/live-chat/conversations');if(r.status===401){location.href='/admin/live-chat';return}const d=await r.json();items=d.conversations;drawNav();if(active){const c=items.find(x=>x.id===active);if(c){closeBtn.disabled=c.status!=='open';selected.textContent=(c.name||'Pengunjung')+' — '+c.status;await pollMessages()}}}catch(e){}}
async function openConversation(c){active=c.id;after=0;list.replaceChildren();drawNav();selected.textContent=c.name||'Pengunjung';send.disabled=c.status!=='open';closeBtn.disabled=c.status!=='open';await pollMessages()}
async function pollMessages(){if(!active)return;const r=await fetch('/api/admin/live-chat/conversations/'+active+'/messages?after='+after);if(!r.ok)return;const d=await r.json();d.messages.forEach(showMessage)}
form.addEventListener('submit',async e=>{e.preventDefault();const value=text.value.trim();if(!active||!value)return;send.disabled=true;try{const r=await fetch('/api/admin/live-chat/conversations/'+active+'/messages',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:value})});const d=await r.json();if(!r.ok)throw Error(d.error||'Balasan gagal dikirim');text.value='';await pollMessages()}catch(err){alert(err.message)}finally{send.disabled=false}});
closeBtn.onclick=async()=>{if(!active)return;const r=await fetch('/api/admin/live-chat/conversations/'+active+'/close',{method:'POST'});if(r.ok)await refresh()};refresh();setInterval(refresh,2500);
</script></body></html>"""

ADMIN_LOGIN_PAGE = r"""<!doctype html><html lang="id"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Login Admin Live Chat</title><style>body{font:15px Arial;background:#f4f8f6;color:#153331}.login{max-width:390px;margin:10vh auto;background:white;padding:25px;border:1px solid #e1ece8;border-radius:14px}label{display:block;margin:13px 0 5px}input{width:100%;box-sizing:border-box;padding:11px;border:1px solid #ceded9;border-radius:8px}button{width:100%;height:42px;margin-top:18px;background:#087f78;color:white;border:0;border-radius:8px}.error{color:#a32222}</style><main class="login"><h1>Login Admin</h1><p>Masuk untuk membalas pesan live chat pengunjung.</p>{% if error %}<p class="error">{{ error }}</p>{% endif %}<form method="post"><label>Username</label><input name="username" autocomplete="username" required><label>Password</label><input type="password" name="password" autocomplete="current-password" required><button>Masuk</button></form></main></html>"""


def register_live_chat(app, db):
    """Register customer and admin live-chat pages/API on an existing Flask app."""
    class LiveConversation(db.Model):
        __tablename__ = "live_conversations"
        id = db.Column(db.String(36), primary_key=True)
        customer_token = db.Column(db.String(64), nullable=False, unique=True, index=True)
        display_name = db.Column(db.String(80), nullable=False, default="Pengunjung")
        status = db.Column(db.String(12), nullable=False, default="open", index=True)
        created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
        updated_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), index=True)

    class LiveMessage(db.Model):
        __tablename__ = "live_messages"
        id = db.Column(db.Integer, primary_key=True)
        conversation_id = db.Column(db.String(36), db.ForeignKey("live_conversations.id", ondelete="CASCADE"), nullable=False, index=True)
        sender = db.Column(db.String(12), nullable=False)
        text = db.Column(db.Text, nullable=False)
        created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), index=True)

    db.create_all()
    bp = Blueprint("human_live_chat", __name__)

    def as_iso(dt):
        return dt.isoformat() if dt else None

    def message_json(message):
        return {"id": message.id, "sender": message.sender, "text": message.text, "created_at": as_iso(message.created_at)}

    def admin_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("live_chat_admin"):
                if request.path.startswith("/api/admin/"):
                    return jsonify({"error": "Login admin diperlukan."}), 401
                return redirect(url_for("human_live_chat.admin_login"))
            return view(*args, **kwargs)
        return wrapped

    def get_customer_conversation():
        token = session.get("live_chat_customer_token")
        if not token:
            return None
        return LiveConversation.query.filter_by(customer_token=token).first()

    @bp.get("/live-chat")
    def customer_page():
        return render_template_string(LIVE_CHAT_PAGE)

    @bp.post("/api/live-chat/conversations")
    def create_conversation():
        conversation = get_customer_conversation()
        if conversation and conversation.status == "open":
            return jsonify({"id": conversation.id, "status": conversation.status})
        token = secrets.token_urlsafe(32)
        conversation = LiveConversation(id=secrets.token_urlsafe(24), customer_token=token)
        db.session.add(conversation)
        db.session.commit()
        session["live_chat_customer_token"] = token
        return jsonify({"id": conversation.id, "status": conversation.status}), 201

    @bp.get("/api/live-chat/messages")
    def customer_messages():
        conversation = get_customer_conversation()
        if not conversation:
            return jsonify({"error": "Percakapan tidak ditemukan."}), 404
        try:
            after = max(0, int(request.args.get("after", 0)))
        except (TypeError, ValueError):
            return jsonify({"error": "Parameter after tidak valid."}), 400
        messages = LiveMessage.query.filter(
            LiveMessage.conversation_id == conversation.id,
            LiveMessage.id > after,
        ).order_by(LiveMessage.id.asc()).limit(100).all()
        return jsonify({"messages": [message_json(item) for item in messages], "status": conversation.status})

    @bp.post("/api/live-chat/messages")
    def customer_send():
        conversation = get_customer_conversation()
        if not conversation:
            return jsonify({"error": "Mulai percakapan terlebih dahulu."}), 404
        if conversation.status != "open":
            return jsonify({"error": "Percakapan sudah ditutup."}), 409
        payload = request.get_json(silent=True) or {}
        text = str(payload.get("text") or "").strip()
        if not text:
            return jsonify({"error": "Pesan tidak boleh kosong."}), 400
        if len(text) > 4000:
            return jsonify({"error": "Pesan maksimal 4000 karakter."}), 400
        message = LiveMessage(conversation_id=conversation.id, sender="customer", text=text)
        conversation.updated_at = datetime.now(timezone.utc)
        db.session.add(message)
        db.session.commit()
        return jsonify({"message": message_json(message)}), 201

    @bp.route("/admin/live-chat", methods=["GET", "POST"])
    def admin_login():
        if session.get("live_chat_admin"):
            return render_template_string(ADMIN_PAGE)
        error = None
        if request.method == "POST":
            username = os.environ.get("ADMIN_USERNAME", "")
            password_hash = os.environ.get("ADMIN_PASSWORD_HASH", "")
            secret_key = os.environ.get("SECRET_KEY", "")
            if not username or not password_hash:
                error = "Admin belum dikonfigurasi. Atur ADMIN_USERNAME dan ADMIN_PASSWORD_HASH di environment hosting."
            elif len(secret_key) < 32 or secret_key == "ini-adalah-secret-key-yang-sangat-rahasia":
                error = "Admin dinonaktifkan sampai SECRET_KEY acak minimal 32 karakter dikonfigurasi."
            else:
                try:
                    valid = request.form.get("username", "") == username and check_password_hash(password_hash, request.form.get("password", ""))
                except (ValueError, TypeError):
                    valid = False
                if valid:
                    session.clear()
                    session["live_chat_admin"] = True
                    session.permanent = True
                    return redirect(url_for("human_live_chat.admin_login"))
                error = "Username atau password salah."
        return render_template_string(ADMIN_LOGIN_PAGE, error=error)

    @bp.get("/admin/live-chat/logout")
    def admin_logout():
        session.pop("live_chat_admin", None)
        return redirect(url_for("human_live_chat.admin_login"))

    @bp.get("/api/admin/live-chat/conversations")
    @admin_required
    def admin_conversations():
        conversations = LiveConversation.query.order_by(LiveConversation.updated_at.desc()).limit(200).all()
        return jsonify({"conversations": [{
            "id": item.id,
            "name": item.display_name,
            "status": item.status,
            "created_at": as_iso(item.created_at),
            "updated_at": as_iso(item.updated_at),
        } for item in conversations]})

    @bp.get("/api/admin/live-chat/conversations/<conversation_id>/messages")
    @admin_required
    def admin_messages(conversation_id):
        conversation = db.session.get(LiveConversation, conversation_id)
        if not conversation:
            abort(404)
        try:
            after = max(0, int(request.args.get("after", 0)))
        except (TypeError, ValueError):
            return jsonify({"error": "Parameter after tidak valid."}), 400
        messages = LiveMessage.query.filter(
            LiveMessage.conversation_id == conversation_id,
            LiveMessage.id > after,
        ).order_by(LiveMessage.id.asc()).limit(200).all()
        return jsonify({"messages": [message_json(item) for item in messages]})

    @bp.post("/api/admin/live-chat/conversations/<conversation_id>/messages")
    @admin_required
    def admin_send(conversation_id):
        conversation = db.session.get(LiveConversation, conversation_id)
        if not conversation:
            abort(404)
        if conversation.status != "open":
            return jsonify({"error": "Percakapan sudah ditutup."}), 409
        payload = request.get_json(silent=True) or {}
        text = str(payload.get("text") or "").strip()
        if not text:
            return jsonify({"error": "Balasan tidak boleh kosong."}), 400
        if len(text) > 4000:
            return jsonify({"error": "Balasan maksimal 4000 karakter."}), 400
        message = LiveMessage(conversation_id=conversation.id, sender="admin", text=text)
        conversation.updated_at = datetime.now(timezone.utc)
        db.session.add(message)
        db.session.commit()
        return jsonify({"message": message_json(message)}), 201

    @bp.post("/api/admin/live-chat/conversations/<conversation_id>/close")
    @admin_required
    def admin_close(conversation_id):
        conversation = db.session.get(LiveConversation, conversation_id)
        if not conversation:
            abort(404)
        conversation.status = "closed"
        conversation.updated_at = datetime.now(timezone.utc)
        db.session.commit()
        return jsonify({"status": conversation.status})

    app.register_blueprint(bp)
    return app
