from flask import Blueprint, request, jsonify
from models.forum import Topic, ForumCategory, db
from datetime import datetime, timedelta
from utils.decorators import login_required
from utils.validators import validate_forum_topic
from sqlalchemy import desc

# Création du Blueprint
forum = Blueprint('forum', __name__)

# ============================================================================
# ROUTES POUR LA GESTION DES TOPICS
# ============================================================================

@forum.route('/topics', methods=['GET'])
def get_topics():
    """
    Liste tous les topics avec filtres optionnels
    
    Query params:
    - category: Filtre par catégorie
    - sort: 'recent' | 'hot' | 'views' | 'replies'
    - page: Numéro de page (pagination)
    - limit: Nombre de topics par page
    """
    try:
        # Paramètres de pagination
        page = int(request.args.get('page', 1))
        limit = min(int(request.args.get('limit', 20)), 50)  # Max 50 topics par page
        
        # Construction de la requête de base
        query = Topic.query
        
        # Filtre par catégorie
        category = request.args.get('category')
        if category and category.upper() in ForumCategory.__members__:
            query = query.filter_by(category=ForumCategory[category.upper()])
        
        # Tri des résultats
        sort = request.args.get('sort', 'recent').lower()
        if sort == 'hot':
            query = query.filter_by(is_hot=True)
        elif sort == 'views':
            query = query.order_by(desc(Topic.views))
        elif sort == 'replies':
            query = query.order_by(desc(Topic.replies_count))
        else:  # 'recent' par défaut
            query = query.order_by(desc(Topic.created_at))
            
        # Épinglés toujours en premier
        query = query.order_by(desc(Topic.is_pinned))
        
        # Pagination
        paginated = query.paginate(page=page, per_page=limit, error_out=False)
        
        topics = [{
            'id': t.id,
            'title': t.title,
            'category': {
                'name': t.category.name,
                'display_name': t.category.display_name,
                'emoji': t.category.emoji,
                'color': t.category.color
            },
            'views': t.views,
            'replies_count': t.replies_count,
            'is_pinned': t.is_pinned,
            'is_locked': t.is_locked,
            'is_hot': t.is_hot,
            'created_at': t.created_at.isoformat()
        } for t in paginated.items]
        
        return jsonify({
            'topics': topics,
            'total': paginated.total,
            'pages': paginated.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@forum.route('/topics', methods=['POST'])
@login_required
def create_topic():
    """
    Crée un nouveau topic
    
    Body:
    {
        "title": string,
        "content": string,
        "category": string (nom de la catégorie)
    }
    """
    try:
        data = request.get_json()
        
        # Validation des données
        if not validate_forum_topic(data):
            return jsonify({'error': 'Données invalides'}), 400
            
        # Vérification de la catégorie
        category_name = data.get('category', '').upper()
        if category_name not in ForumCategory.__members__:
            return jsonify({'error': 'Catégorie invalide'}), 400
            
        # Création du topic
        new_topic = Topic(
            title=data['title'],
            content=data['content'],
            category=ForumCategory[category_name],
            author_id=request.user.id  # Utilisateur authentifié depuis @login_required
        )
        
        db.session.add(new_topic)
        db.session.commit()
        
        return jsonify({
            'message': 'Topic créé avec succès',
            'topic_id': new_topic.id
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@forum.route('/topics/<int:topic_id>', methods=['GET'])
def get_topic(topic_id):
    """
    Récupère les détails d'un topic spécifique
    Incrémente le compteur de vues
    """
    try:
        topic = Topic.query.get_or_404(topic_id)
        
        # Incrémentation des vues
        topic.views += 1
        db.session.commit()
        
        return jsonify({
            'id': topic.id,
            'title': topic.title,
            'content': topic.content,
            'category': {
                'name': topic.category.name,
                'display_name': topic.category.display_name,
                'emoji': topic.category.emoji,
                'color': topic.category.color
            },
            'author': {
                'id': topic.author_id,
                'username': topic.author.username
            },
            'views': topic.views,
            'replies_count': topic.replies_count,
            'is_pinned': topic.is_pinned,
            'is_locked': topic.is_locked,
            'is_hot': topic.is_hot,
            'created_at': topic.created_at.isoformat()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 404

@forum.route('/topics/<int:topic_id>', methods=['PUT'])
@login_required
def update_topic(topic_id):
    """
    Met à jour un topic existant
    Seul l'auteur ou un modérateur peut modifier
    """
    try:
        topic = Topic.query.get_or_404(topic_id)
        
        # Vérification des permissions
        if topic.author_id != request.user.id and not request.user.is_moderator:
            return jsonify({'error': 'Permission refusée'}), 403
            
        data = request.get_json()
        
        # Validation des données
        if not validate_forum_topic(data, update=True):
            return jsonify({'error': 'Données invalides'}), 400
            
        # Mise à jour des champs autorisés
        if 'title' in data:
            topic.title = data['title']
        if 'content' in data:
            topic.content = data['content']
        if 'category' in data and request.user.is_moderator:
            category_name = data['category'].upper()
            if category_name in ForumCategory.__members__:
                topic.category = ForumCategory[category_name]
                
        # Champs réservés aux modérateurs
        if request.user.is_moderator:
            if 'is_pinned' in data:
                topic.is_pinned = data['is_pinned']
            if 'is_locked' in data:
                topic.is_locked = data['is_locked']
                
        db.session.commit()
        return jsonify({'message': 'Topic mis à jour avec succès'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@forum.route('/topics/<int:topic_id>', methods=['DELETE'])
@login_required
def delete_topic(topic_id):
    """
    Supprime un topic
    Seul l'auteur ou un modérateur peut supprimer
    """
    try:
        topic = Topic.query.get_or_404(topic_id)
        
        # Vérification des permissions
        if topic.author_id != request.user.id and not request.user.is_moderator:
            return jsonify({'error': 'Permission refusée'}), 403
            
        db.session.delete(topic)
        db.session.commit()
        
        return jsonify({'message': 'Topic supprimé avec succès'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

# ============================================================================
# ROUTES POUR LES CATÉGORIES
# ============================================================================

@forum.route('/categories', methods=['GET'])
def get_categories():
    """
    Liste toutes les catégories disponibles
    """
    categories = [{
        'name': cat.name,
        'display_name': cat.display_name,
        'emoji': cat.emoji,
        'color': cat.color
    } for cat in ForumCategory]
    
    return jsonify({'categories': categories}), 200

# ============================================================================
# TÂCHES PÉRIODIQUES (à exécuter via Celery ou autre)
# ============================================================================

def update_hot_topics():
    """
    Met à jour les topics "hot" basé sur l'activité récente
    À exécuter périodiquement (ex: toutes les heures)
    """
    # Critères pour un topic "hot":
    # - 10+ réponses dans les dernières 24h
    yesterday = datetime.utcnow() - timedelta(days=1)
    
    # Réinitialisation de tous les topics hot
    Topic.query.update({Topic.is_hot: False})
    
    # Identification des nouveaux topics hot
    hot_topics = Topic.query.filter(
        Topic.replies_count >= 10,
        Topic.created_at >= yesterday
    ).all()
    
    for topic in hot_topics:
        topic.is_hot = True
        
    db.session.commit()
