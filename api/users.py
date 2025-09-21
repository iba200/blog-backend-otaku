
# ============================================================================
# 8. api/users.py - ROUTES GESTION UTILISATEURS ET PROFILS
# ============================================================================

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import desc
from models.user import User, UserRank, db

users_bp = Blueprint('users', __name__)

@users_bp.route('', methods=['GET'])
def get_users():
    """
    LISTE UTILISATEURS AVEC PAGINATION ET TRI
    
    PARAMÈTRES :
    - page : numéro page
    - per_page : utilisateurs par page  
    - sort : points|created_at|username (défaut points)
    - search : recherche par username
    
    USAGE : page classement, recherche membres
    """
    
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    
    query = User.query
    
    # ========== RECHERCHE ==========
    search = request.args.get('search')
    if search:
        search_term = f'%{search}%'
        query = query.filter(User.username.ilike(search_term))
    
    # ========== TRI ==========
    sort_by = request.args.get('sort', 'points')
    sort_options = {
        'points': desc(User.points),       # Classement par points
        'created_at': desc(User.created_at),  # Plus récents
        'username': User.username.asc()    # Alphabétique
    }
    
    if sort_by in sort_options:
        query = query.order_by(sort_options[sort_by])
    
    # ========== PAGINATION ==========
    try:
        pagination = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        # AJOUT POSITION CLASSEMENT
        users = []
        for i, user in enumerate(pagination.items):
            user_data = user.to_dict()
            if sort_by == 'points':
                # Position dans classement global
                user_data['rank_position'] = (page - 1) * per_page + i + 1
            users.append(user_data)
        
        return jsonify({
            'users': users,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': pagination.total,
                'pages': pagination.pages,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@users_bp.route('/<int:user_id>', methods=['GET'])
def get_user(user_id):
    """
    PROFIL UTILISATEUR COMPLET
    
    DONNÉES INCLUSES :
    - Infos profil complètes  
    - Articles récents
    - Topics récents
    - Statistiques détaillées
    """
    
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'Utilisateur introuvable'}), 404
    
    # ARTICLES RÉCENTS (5 derniers publiés)
    recent_articles = user.articles.filter_by(is_published=True)\
                          .order_by(desc(Article.created_at))\
                          .limit(5).all()
    
    # TOPICS RÉCENTS FORUM
    recent_topics = user.topics.order_by(desc(Topic.created_at))\
                        .limit(5).all()
    
    # POSITION CLASSEMENT GLOBAL
    rank_position = User.query.filter(User.points > user.points).count() + 1
    
    return jsonify({
        'user': user.to_dict(),
        'rank_position': rank_position,
        'recent_articles': [article.to_dict_summary() for article in recent_articles],
        'recent_topics': [topic.to_dict() for topic in recent_topics],
        'stats': {
            'total_articles': user.articles.filter_by(is_published=True).count(),
            'total_topics': user.topics.count(),
            'total_comments': user.comments.count(),
            'total_likes_received': sum(article.likes_count for article in user.articles)
        }
    })

@users_bp.route('/me', methods=['PUT'])
@jwt_required()
def update_profile():
    """
    MODIFICATION PROFIL UTILISATEUR CONNECTÉ
    
    CHAMPS MODIFIABLES :
    - bio, location, website
    - avatar_url, cover_image_url
    - PAS username/email (sécurité)
    """
    
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': 'Utilisateur introuvable'}), 404
    
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Données JSON requises'}), 400
    
    # ========== CHAMPS MODIFIABLES ==========
    modifiable_fields = ['bio', 'location', 'website', 'avatar_url', 'cover_image_url']
    
    try:
        for field in modifiable_fields:
            if field in data:
                setattr(user, field, data[field])
        
        # VALIDATION BASIQUE URL
        if 'website' in data and data['website']:
            if not data['website'].startswith(('http://', 'https://')):
                return jsonify({'error': 'URL website invalide'}), 400
        
        db.session.commit()
        
        return jsonify({
            'message': 'Profil modifié avec succès! ✨',
            'user': user.to_dict()
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@users_bp.route('/leaderboard', methods=['GET'])
def get_leaderboard():
    """
    CLASSEMENT GLOBAL UTILISATEURS
    
    FONCTIONNALITÉS :
    - Top 100 par points
    - Groupé par rangs
    - Statistiques par rang
    """
    
    # TOP UTILISATEURS
    top_users = User.query.order_by(desc(User.points)).limit(100).all()
    
    # STATISTIQUES PAR RANG
    rank_stats = {}
    for rank in UserRank:
        count = User.query.filter(User.points >= rank.min_points).count()
        rank_stats[rank.name] = {
            'display_name': rank.display_name,
            'emoji': rank.emoji,
            'min_points': rank.min_points,
            'user_count': count
        }
    
    return jsonify({
        'leaderboard': [
            {
                **user.to_dict(),
                'position': i + 1
            }
            for i, user in enumerate(top_users)
        ],
        'rank_stats': rank_stats,
        'total_users': User.query.count()
    })