
# ============================================================================
# 1. app.py - FACTORY PATTERN POUR L'APPLICATION FLASK
# ============================================================================

from flask import Flask, jsonify
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from datetime import timedelta
import os
from models import db

# Extensions Flask
migrate = Migrate()
jwt = JWTManager()

def create_app(config_name='development'):
    """
    FACTORY PATTERN : Crée et configure une instance Flask
    """
    app = Flask(__name__)
    
    # ========== CONFIGURATION ==========
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-CHANGE-IN-PRODUCTION')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///otaku_forum.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Configuration JWT
    app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'jwt-secret-key-CHANGE-IN-PRODUCTION')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=1)
    app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)
    
    # Configuration CORS
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # Initialisation des extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    
    with app.app_context():
        # Import des modèles
        from models import user, forum, article, comment
        
        # Import des blueprints
        from api.auth import auth_bp
        from api.users import users_bp
        from api.forum import forum
        from api.articles import articles_bp
        from api.comments import comments
        
        # Enregistrement des blueprints
        app.register_blueprint(auth_bp, url_prefix='/api/v1/auth')
        app.register_blueprint(users_bp, url_prefix='/api/v1/users')
        app.register_blueprint(forum, url_prefix='/api/v1/forum')
        app.register_blueprint(articles_bp, url_prefix='/api/v1/articles')
        app.register_blueprint(comments, url_prefix='/api/v1/comments')
        
        @app.route('/api/v1/health')
        def health_check():
            return jsonify({
                'status': 'OK',
                'message': 'Otaku Forum API is running! 🔥'
            })
        
        # Création des tables
        db.create_all()
    
    return app