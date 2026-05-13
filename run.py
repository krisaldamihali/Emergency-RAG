from app import create_app
from app.config import FLASK_DEBUG

app = create_app()

if __name__ == "__main__":
    # In production, use a WSGI server like Gunicorn
    app.run(host="0.0.0.0", port=5000, debug=FLASK_DEBUG)
