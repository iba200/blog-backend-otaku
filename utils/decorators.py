from functools import wraps
from flask import request, jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from models.user import User

def login_required(f):
    """
    Décorateur pour protéger les routes qui nécessitent une authentification
    Vérifie le JWT et ajoute l'utilisateur à request
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            # Vérifie le token JWT
            verify_jwt_in_request()
            
            # Récupère l'ID utilisateur du token
            user_id = get_jwt_identity()
            
            # Récupère l'utilisateur complet depuis la BD
            user = User.query.get(user_id)
            if not user:
                return jsonify({'error': 'Utilisateur non trouvé'}), 401
                
            # Ajoute l'utilisateur à l'objet request pour accès facile
            request.user = user
            
            return f(*args, **kwargs)
            
        except Exception as e:
            return jsonify({'error': 'Non authentifié'}), 401
            
    return decorated_function

def moderator_required(f):
    """
    Décorateur pour protéger les routes réservées aux modérateurs
    Doit être utilisé après @login_required
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not request.user.is_moderator:
            return jsonify({'error': 'Permission refusée - Modérateur requis'}), 403
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """
    Décorateur pour protéger les routes réservées aux administrateurs
    Doit être utilisé après @login_required
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not request.user.is_admin:
            return jsonify({'error': 'Permission refusée - Administrateur requis'}), 403
        return f(*args, **kwargs)
    return decorated_function
