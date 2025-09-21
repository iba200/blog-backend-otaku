from flask import Blueprint, request, jsonify
from models.comment import Comment, db
from models.article import Article
from models.user import User
from utils.decorators import login_required, moderator_required
from utils.validators import sanitize_html
from sqlalchemy import desc
from datetime import datetime

comments = Blueprint('comments', __name__)

# ============================================================================
# ROUTES POUR LA GESTION DES COMMENTAIRES
# ============================================================================

@comments.route('/', methods=['POST'])
@login_required
def create_comment():
    """
    Crée un nouveau commentaire
    
    Body:
    {
        "content": string,
        "article_id": int,
        "parent_id": int (optionnel)
    }
    """
    try:
        data = request.get_json()
        
        # Validation des données
        if not data.get('content') or not data.get('article_id'):
            return jsonify({'error': 'Contenu et ID article requis'}), 400
            
        # Vérification de l'existence de l'article
        article = Article.query.get_or_404(data['article_id'])
        
        # Vérification du parent si spécifié
        parent_id = data.get('parent_id')
        if parent_id:
            parent = Comment.query.get_or_404(parent_id)
            # Vérifier que le parent appartient au même article
            if parent.article_id != article.id:
                return jsonify({'error': 'Commentaire parent invalide'}), 400
                
            # Vérifier la profondeur maximale (limiter à 3 niveaux)
            if parent.get_depth() >= 2:
                return jsonify({'error': 'Profondeur maximale de réponses atteinte'}), 400
                
        # Création du commentaire
        new_comment = Comment(
            content=sanitize_html(data['content']),
            author_id=request.user.id,
            article_id=article.id,
            parent_id=parent_id
        )
        
        db.session.add(new_comment)
        db.session.commit()
        
        return jsonify(new_comment.to_dict()), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@comments.route('/<int:comment_id>', methods=['GET'])
def get_comment(comment_id):
    """
    Récupère un commentaire et ses réponses
    """
    try:
        comment = Comment.query.get_or_404(comment_id)
        return jsonify(comment.to_dict(include_replies=True)), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 404

@comments.route('/article/<int:article_id>', methods=['GET'])
def get_article_comments(article_id):
    """
    Liste les commentaires d'un article
    
    Query params:
    - sort: 'recent' | 'popular'
    - page: Numéro de page
    - limit: Nombre de commentaires par page
    """
    try:
        # Paramètres de pagination
        page = int(request.args.get('page', 1))
        limit = min(int(request.args.get('limit', 20)), 50)
        
        # Construction de la requête de base
        # Ne récupérer que les commentaires racine (sans parent)
        query = Comment.query.filter_by(
            article_id=article_id,
            parent_id=None
        )
        
        # Tri des résultats
        sort = request.args.get('sort', 'recent').lower()
        if sort == 'popular':
            query = query.order_by(desc(Comment.likes_count))
        else:  # 'recent' par défaut
            query = query.order_by(desc(Comment.created_at))
            
        # Pagination
        paginated = query.paginate(page=page, per_page=limit, error_out=False)
        
        # Formatage de la réponse
        comments = [comment.to_dict(include_replies=True) for comment in paginated.items]
        
        return jsonify({
            'comments': comments,
            'total': paginated.total,
            'pages': paginated.pages,
            'current_page': page
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@comments.route('/<int:comment_id>', methods=['PUT'])
@login_required
def update_comment(comment_id):
    """
    Met à jour un commentaire
    Seul l'auteur peut modifier son commentaire
    
    Body:
    {
        "content": string
    }
    """
    try:
        comment = Comment.query.get_or_404(comment_id)
        
        # Vérification des permissions
        if comment.author_id != request.user.id:
            return jsonify({'error': 'Permission refusée'}), 403
            
        data = request.get_json()
        
        if not data.get('content'):
            return jsonify({'error': 'Contenu requis'}), 400
            
        # Mise à jour du commentaire
        comment.content = sanitize_html(data['content'])
        db.session.commit()
        
        return jsonify(comment.to_dict()), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@comments.route('/<int:comment_id>', methods=['DELETE'])
@login_required
def delete_comment(comment_id):
    """
    Supprime un commentaire
    Seul l'auteur ou un modérateur peut supprimer
    """
    try:
        comment = Comment.query.get_or_404(comment_id)
        
        # Vérification des permissions
        if comment.author_id != request.user.id and not request.user.is_moderator:
            return jsonify({'error': 'Permission refusée'}), 403
            
        db.session.delete(comment)
        db.session.commit()
        
        return jsonify({'message': 'Commentaire supprimé'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@comments.route('/<int:comment_id>/like', methods=['POST'])
@login_required
def like_comment(comment_id):
    """
    Ajoute/retire un like sur un commentaire
    """
    try:
        comment = Comment.query.get_or_404(comment_id)
        
        # Vérifier si l'utilisateur a déjà liké
        if request.user.id in [like.user_id for like in comment.likes]:
            # Retirer le like
            comment.likes = [like for like in comment.likes if like.user_id != request.user.id]
            comment.likes_count -= 1
        else:
            # Ajouter le like
            from models.like import Like
            new_like = Like(user_id=request.user.id, comment_id=comment.id)
            comment.likes.append(new_like)
            comment.likes_count += 1
            
        db.session.commit()
        
        return jsonify({
            'likes_count': comment.likes_count,
            'liked_by_user': request.user.id in [like.user_id for like in comment.likes]
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

# ============================================================================
# ROUTES DE MODÉRATION
# ============================================================================

@comments.route('/<int:comment_id>/moderate', methods=['POST'])
@login_required
@moderator_required
def moderate_comment(comment_id):
    """
    Actions de modération sur un commentaire
    
    Body:
    {
        "action": "hide" | "restore" | "flag",
        "reason": string (optionnel)
    }
    """
    try:
        comment = Comment.query.get_or_404(comment_id)
        data = request.get_json()
        
        action = data.get('action')
        reason = data.get('reason', '')
        
        if action == 'hide':
            comment.is_hidden = True
            comment.moderation_reason = reason
        elif action == 'restore':
            comment.is_hidden = False
            comment.moderation_reason = None
        elif action == 'flag':
            comment.is_flagged = True
            comment.flag_reason = reason
        else:
            return jsonify({'error': 'Action invalide'}), 400
            
        db.session.commit()
        
        return jsonify(comment.to_dict()), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400
