
# ============================================================================
# 7. api/articles.py - ROUTES CRUD ARTICLES
# ============================================================================

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from sqlalchemy import or_
from models.article import Article, ArticleCategory, db
from models.user import User

articles_bp = Blueprint('articles', __name__)

@articles_bp.route('', methods=['GET'])
def get_articles():
    """
    LISTE PAGINÉE D'ARTICLES AVEC FILTRES
    
    PARAMÈTRES QUERY :
    - page : numéro page (défaut 1)
    - per_page : articles par page (défaut 10, max 50)
    - category : filtre par catégorie
    - featured : true pour articles featured seulement
    - search : recherche titre/contenu
    - sort : created_at|views|likes (défaut created_at)
    - order : desc|asc (défaut desc)
    
    EXEMPLE : GET /api/v1/articles?category=ANIME&page=2&per_page=5
    """
    
    # ========== PAGINATION ==========
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 10, type=int), 50)
    # min(per_page, 50) : protection contre abus (évite surcharge serveur)
    
    # ========== QUERY DE BASE ==========
    query = Article.query.filter_by(is_published=True)
    # SÉCURITÉ : seuls articles publiés visibles publiquement
    # EXCEPTION : auteur peut voir ses brouillons (route séparée)
    
    # ========== FILTRES ==========
    category = request.args.get('category')
    if category:
        try:
            # VALIDATION : catégorie existe
            cat_enum = ArticleCategory[category.upper()]
            query = query.filter_by(category=cat_enum)
        except KeyError:
            return jsonify({'error': f'Catégorie invalide: {category}'}), 400
    
    if request.args.get('featured') == 'true':
        query = query.filter_by(featured=True)
    
    # ========== RECHERCHE TEXTUELLE ==========
    search = request.args.get('search')
    if search:
        search_term = f'%{search}%'
        query = query.filter(
            or_(
                Article.title.ilike(search_term),
                Article.content.ilike(search_term)
            )
        )
        # ilike : LIKE insensible à la casse (PostgreSQL)
        # or_ : recherche dans titre OU contenu
        # ALTERNATIVES : recherche full-text, ElasticSearch pour gros volumes
    
    # ========== TRI ==========
    sort_by = request.args.get('sort', 'created_at')
    order = request.args.get('order', 'desc')
    
    sort_options = {
        'created_at': Article.created_at,
        'views': Article.views,
        'likes': Article.likes_count
    }
    
    if sort_by not in sort_options:
        return jsonify({'error': f'Tri invalide: {sort_by}'}), 400
    
    sort_column = sort_options[sort_by]
    if order == 'asc':
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())
    
    # ========== EXÉCUTION PAGINÉE ==========
    try:
        pagination = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False  # Pas d'exception si page vide
        )
        
        articles = [article.to_dict_summary() for article in pagination.items]
        # to_dict_summary() : version allégée pour performance
        
        return jsonify({
            'articles': articles,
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

@articles_bp.route('/<int:article_id>', methods=['GET'])
def get_article(article_id):
    """
    RÉCUPÈRE ARTICLE COMPLET + INCRÉMENTE VUES
    
    LOGIQUE :
    1. Trouve article publié
    2. Incrémente compteur vues
    3. Retourne contenu complet + commentaires
    """
    
    article = Article.query.filter_by(id=article_id, is_published=True).first()
    if not article:
        return jsonify({'error': 'Article introuvable'}), 404
    
    # INCRÉMENT VUES
    article.views += 1
    db.session.commit()
    
    # COMMENTAIRES (optionnel, peut être route séparée)
    comments = article.comments.filter_by(parent_id=None).order_by(Comment.created_at).all()
    comments_data = [comment.to_dict(include_replies=True) for comment in comments]
    
    return jsonify({
        'article': article.to_dict(),
        'comments': comments_data
    })

@articles_bp.route('', methods=['POST'])
@jwt_required()
def create_article():
    """
    CRÉE NOUVEL ARTICLE
    
    AUTHENTIFICATION : JWT requis
    PERMISSIONS : tous utilisateurs connectés (ou role check)
    VALIDATION : titre, contenu, catégorie obligatoires
    """
    
    user_id = get_jwt_identity()
    data = request.get_json()
    title = data.get('title')
    content = data.get('content')
    summary = data.get('summary', '')
    category = data.get('category')
    tags = data.get('tags', [])
    image_url = data.get('image_url', '')
    is_published = data.get('is_published', False)
    featured = data.get('featured', False)  

    