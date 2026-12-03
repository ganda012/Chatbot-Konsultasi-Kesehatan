"""Development entry point; also registers the human live-chat feature."""
from app import create_app, db
from live_chat import register_live_chat


app = create_app()
register_live_chat(app, db)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
