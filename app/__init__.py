from flask import Flask, render_template
from flask_cors import CORS
from app.config import BASE_DIR, SECRET_KEY, FLASK_DEBUG
from app.routes.chat import chat_bp
from app.routes.health import health_bp

def create_app():
    app = Flask(__name__, 
                template_folder=str(BASE_DIR / "frontend" / "templates"),
                static_folder=str(BASE_DIR / "frontend" / "static"))
    
    app.secret_key = SECRET_KEY
    CORS(app)
    
    # Register Blueprints
    app.register_blueprint(chat_bp, url_prefix="/api")
    app.register_blueprint(health_bp, url_prefix="/api")
    
    @app.route("/")
    def index():
        return render_template("index.html")
    
    return app
