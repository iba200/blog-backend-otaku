# ============================================================================
# 3. api/auth.py - ROUTES D'AUTHENTIFICATION JWT
# ============================================================================

from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from models.user import User, db
from datetime import datetime

# BLUEPRINT : module Flask pour grouper routes liées
# POURQUOI auth_bp ?
# - Organisation : toutes les routes auth dans un fichier
# - Réutilisable : peut être enregistré sur plusieurs apps
# - Préfixe URL automatique : /api/v1/auth/login
auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    """
    INSCRIPTION NOUVEL UTILISATEUR
    
    FLOW :
    1. Récupère données JSON 
    2. Valide champs obligatoires
    3. Vérifie unicité username/email
    4. Crée utilisateur avec mot de passe hashé
    5. Génère tokens JWT
    6. Retourne user + tokens
    
    POURQUOI CE FLOW ?
    - Validation tôt : économise ressources
    - Transactions : rollback si erreur
    - Tokens immédiat : UX fluide (pas besoin login après register)
    """
    
    try:
        # ========== RÉCUPÉRATION DONNÉES ==========
        data = request.get_json()
        # get_json() : parse le body JSON de la requête
        # POURQUOI TRY/EXCEPT ? JSON malformé peut lever exception
        
        # ========== VALIDATION BASIQUE ==========
        if not data.get('username') or not data.get('email') or not data.get('password'):
            return jsonify({'error': 'Tous les champs sont obligatoires'}), 400
        
        # POURQUOI .get() AU LIEU DE [] ?
        # .get() retourne None si clé absente (pas d'exception)
        # [] lèverait KeyError si clé manquante
        # 400 : Bad Request (erreur client, pas serveur)
        
        # ========== VALIDATION UNICITÉ ==========
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'error': 'Ce nom d\'utilisateur existe déjà'}), 400
            
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Cette adresse email existe déjà'}), 400
        
        # .first() : récupère premier résultat ou None
        # POURQUOI .first() AU LIEU DE .all() ?
        # Plus efficace, on veut juste savoir si ça existe
        # ALTERNATIVES : .exists() (plus explicite mais SQLAlchemy récent)
        
        # ========== CRÉATION UTILISATEUR ==========
        user = User(
            username=data['username'],
            email=data['email']
        )
        user.set_password(data['password'])  # Hash automatique
        
        # POURQUOI PAS user.password = data['password'] ?
        # Sécurité : set_password() fait le hashing automatiquement
        # Évite oubli de hashing (faille sécurité critique)
        
        db.session.add(user)      # Ajoute à la session (pas encore en BDD)
        db.session.commit()       # Confirme transaction (maintenant en BDD)
        
        # POURQUOI add() PUIS commit() ?
        # Transaction : permet rollback si erreur après add()
        # commit() rend changements permanents et génère l'ID
        
        # ========== GÉNÉRATION TOKENS JWT ==========
        access_token = create_access_token(identity=user.id)
        refresh_token = create_refresh_token(identity=user.id)
        
        # identity : payload JWT, habituellement user.id
        # POURQUOI user.id ET PAS user ?
        # JWT doit être léger, ID suffit pour identifier user
        # Sécurité : moins d'infos dans le token si compromis
        
        return jsonify({
            'message': 'Inscription réussie! Bienvenue dans la communauté otaku! 🎉',
            'user': user.to_dict(),
            'access_token': access_token,
            'refresh_token': refresh_token
        }), 201
        
        # 201 : Created (ressource créée avec succès)
        # POURQUOI 201 AU LIEU DE 200 ?
        # Sémantique HTTP : 201 = création, 200 = récupération/modification
        
    except Exception as e:
        # ========== GESTION D'ERREURS ==========
        db.session.rollback()  # Annule transaction si erreur
        return jsonify({'error': str(e)}), 500
        
        # POURQUOI rollback() ?
        # Si erreur après db.session.add(), évite état incohérent
        # 500 : Internal Server Error (erreur serveur, pas client)
        # PRODUCTION : logger l'erreur, pas l'exposer (sécurité)

@auth_bp.route('/login', methods=['POST'])
def login():
    """
    CONNEXION UTILISATEUR EXISTANT
    
    DIFFÉRENCES AVEC register :
    - Cherche user existant au lieu de créer
    - Vérifie mot de passe au lieu de hash
    - Met à jour last_seen pour tracking activité
    """
    
    try:
        data = request.get_json()
        
        if not data.get('login') or not data.get('password'):
            return jsonify({'error': 'Email/username et mot de passe requis'}), 400
        
        # ========== RECHERCHE UTILISATEUR ==========
        user = User.query.filter(
            (User.email == data['login']) | (User.username == data['login'])
        ).first()
        
        # POURQUOI OR LOGIQUE ?
        # UX : utilisateur peut se connecter avec email OU username
        # | : opérateur OR SQLAlchemy (différent de 'or' Python)
        # ALTERNATIVES : deux requêtes séparées (moins efficace)
        
        if not user or not user.check_password(data['password']):
            return jsonify({'error': 'Identifiants incorrects'}), 401
        
        # POURQUOI MESSAGE GÉNÉRIQUE ?
        # Sécurité : ne pas révéler si email/username existe
        # Évite enumération des comptes
        # 401 : Unauthorized (authentification échouée)
        
        # ========== TRACKING ACTIVITÉ ==========
        user.last_seen = datetime.utcnow()
        db.session.commit()
        
        # POURQUOI TRACKER last_seen ?
        # - Analytics : utilisateurs actifs
        # - UX : "dernière connexion il y a X jours"
        # - Sécurité : détection activité suspecte
        
        # ========== GÉNÉRATION TOKENS ==========
        access_token = create_access_token(identity=user.id)
        refresh_token = create_refresh_token(identity=user.id)
        
        return jsonify({
            'message': f'Connexion réussie! Bienvenue {user.username}! ⚡',
            'user': user.to_dict(),
            'access_token': access_token,
            'refresh_token': refresh_token
        }), 200
        
        # 200 : OK (pas de création, juste authentification)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """
    RENOUVELLE ACCESS TOKEN AVEC REFRESH TOKEN
    
    POURQUOI CE SYSTÈME ?
    - Sécurité : access token court (1 jour)
    - UX : pas besoin de re-login fréquent
    - Contrôle : refresh token peut être révoqué
    
    @jwt_required(refresh=True) :
    - Valide que requête contient refresh token valide
    - refresh=True : spécifiquement refresh token (pas access)
    """
    
    user_id = get_jwt_identity()
    # get_jwt_identity() : extrait 'identity' du token JWT
    # Ici récupère user.id qu'on avait mis dans create_refresh_token()
    
    access_token = create_access_token(identity=user_id)
    return jsonify({'access_token': access_token})
    
    # POURQUOI PAS NOUVEAU REFRESH TOKEN ?
    # Refresh token a durée longue (30 jours), pas besoin renouveler
    # ALTERNATIVES : rotation des refresh tokens (plus sécurisé, plus complexe)

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """
    RÉCUPÈRE PROFIL UTILISATEUR CONNECTÉ
    
    @jwt_required() : valide access token (pas refresh)
    UTILISATION : frontend récupère infos user au chargement app
    """
    
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    # .get() : récupère par primary key (plus direct que filter_by)
    # POURQUOI VÉRIFIER SI user EXISTE ?
    # Token peut être valide mais user supprimé entre temps
    
    if not user:
        return jsonify({'error': 'Utilisateur introuvable'}), 404
    
    return jsonify({'user': user.to_dict()})
