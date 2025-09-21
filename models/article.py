# ============================================================================
# 4. models/article.py - MODÈLE ARTICLES AVEC CATÉGORIES
# ============================================================================

from datetime import datetime
from enum import Enum
from models import db

class ArticleCategory(Enum):
    """
    CATÉGORIES D'ARTICLES DU BLOG
    
    POURQUOI ENUM PLUTÔT QUE STRING LIBRE ?
    - Cohérence : impossible de créer catégorie "anmie" par erreur
    - Frontend : liste fixe pour dropdown/filtres
    - Base de données : contrainte d'intégrité automatique
    - Évolution : facile d'ajouter/renommer catégories
    
    VALEURS CHOISIES :
    - Correspondent aux centres d'intérêt de votre frontend
    - Assez larges pour couvrir tout le contenu
    - Pas trop nombreuses (UX navigation)
    
    ALTERNATIVES :
    - Table Category séparée (plus flexible, relations many-to-many)
    - Tags libres (plus flexible mais moins structuré)
    - Hiérarchie catégories/sous-catégories (plus complexe)
    """
    ANIME = "Anime"
    MANGA = "Manga" 
    GAMING = "Gaming"
    COSPLAY = "Cosplay"
    CULTURE = "Culture"
    GUIDE = "Guide"

class Article(db.Model):
    """
    MODÈLE ARTICLE DE BLOG
    
    FONCTIONNALITÉS :
    - Contenu riche (titre, résumé, contenu complet)
    - Catégorisation et tagging
    - Statistiques (vues, likes)
    - Publication programmée
    - Relations avec auteur et commentaires
    """
    
    __tablename__ = 'articles'
    
    # ========== COLONNES PRINCIPALES ==========
    id = db.Column(db.Integer, primary_key=True)
    
    title = db.Column(db.String(200), nullable=False)
    # 200 caractères : limite raisonnable pour titre
    # POURQUOI PAS Text ? SEO et performance (index plus efficace)
    # nullable=False : titre obligatoire pour cohérence
    
    summary = db.Column(db.Text)
    # Text : résumé peut être long (quelques paragraphes)
    # nullable=True : optionnel, peut être généré auto du contenu
    # USAGE : aperçu dans listes d'articles, meta description SEO
    
    content = db.Column(db.Text, nullable=False)
    # Text : contenu principal, longueur illimitée
    # POURQUOI Text ET PAS LongText/MediumText ?
    # SQLAlchemy abstraction, adapte selon SGBD (MySQL vs PostgreSQL)
    # ALTERNATIVES : stockage séparé (fichiers, S3) pour très gros contenus
    
    image_url = db.Column(db.String(255))
    # Image de couverture article
    # POURQUOI URL ET PAS STOCKAGE LOCAL ?
    # - CDN : performance (cache, géolocalisation)
    # - Simplicité : pas de gestion upload/resize dans cette version
    # - Évolutivité : facile de changer de service (Cloudinary, AWS)
    # ALTERNATIVES : upload local + nginx, base64 embedded (non recommandé)
    
    # ========== CATÉGORISATION ==========
    category = db.Column(db.Enum(ArticleCategory), nullable=False)
    # ENUM : garantit valeurs valides
    # nullable=False : chaque article doit avoir une catégorie
    # POURQUOI UNE SEULE CATÉGORIE ?
    # - Simplicité navigation
    # - Évite dispersion du contenu
    # - Tags disponibles pour classification fine
    
    tags = db.Column(db.JSON)
    # JSON : liste de strings ['demon-slayer', 'review', 'season-2']
    # POURQUOI JSON ?
    # - Flexible : nombre variable de tags
    # - Requêtes : recherche dans JSON supportée (PostgreSQL, MySQL 5.7+)
    # - Simple : pas besoin table many-to-many pour cette version
    # ALTERNATIVES : table Tag + ArticleTag (normalisé, plus complexe)
    # EXEMPLE stockage : ["anime", "review", "demon-slayer", "2024"]
    
    # ========== STATISTIQUES ==========
    views = db.Column(db.Integer, default=0)
    # Compteur vues article
    # POURQUOI EN BASE ?
    # - Tri par popularité
    # - Analytics simples
    # - Motivation auteurs
    # ALTERNATIVES : analytics externe (Google, Mixpanel), cache Redis
    
    likes_count = db.Column(db.Integer, default=0)
    # Compteur likes (dénormalisé pour performance)
    # POURQUOI DÉNORMALISER ?
    # - Performance : évite COUNT() à chaque affichage
    # - UX : affichage instantané
    # MAINTENANCE : incrémenté/décrémenté dans routes like/unlike
    # ALTERNATIVES : table Like + COUNT() (normalisé, plus lent)
    
    # ========== PUBLICATION ==========
    is_published = db.Column(db.Boolean, default=True)
    # Contrôle visibilité publique
    # POURQUOI Boolean ET PAS ENUM ?
    # - Simple : publié ou brouillon
    # - Performance : index boolean plus efficace
    # USAGE : filter_by(is_published=True) dans requêtes publiques
    # ALTERNATIVES : status enum (draft, published, archived, deleted)
    
    featured = db.Column(db.Boolean, default=False)
    # Article mis en avant (homepage, spotlight)
    # POURQUOI SÉPARÉ DE is_published ?
    # - Logique différente : publication vs promotion
    # - Flexibilité : article publié mais pas featured
    # USAGE : query pour slider homepage, section "À la une"
    
    # ========== RELATIONS ==========
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    # FOREIGN KEY vers users.id
    # nullable=False : chaque article a un auteur
    # POURQUOI PAS CASCADE DELETE ?
    # - Préservation contenu si user supprimé
    # - ALTERNATIVES : user anonyme, soft delete users
    
    comments = db.relationship('Comment', backref='article', lazy='dynamic', cascade='all, delete-orphan')
    # lazy='dynamic' : retourne query, pas objets (performance)
    # cascade='all, delete-orphan' : supprime commentaires si article supprimé
    # POURQUOI CASCADE ICI ET PAS POUR author ?
    # - Commentaires sans article n'ont pas de sens
    # - Users peuvent exister sans leurs articles
    
    # ========== TIMESTAMPS ==========
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    published_at = db.Column(db.DateTime)
    
    # published_at séparé de created_at
    # POURQUOI ?
    # - Articles créés en brouillon (created_at) puis publiés (published_at)
    # - Chronologie publication différente de création
    # - NULL si jamais publié (is_published=False)
    # USAGE : tri chronologique public, programmation publication
    
    def to_dict(self):
        """
        SÉRIALISATION POUR API
        
        STRUCTURE RÉFLÉCHIE :
        - Infos article complètes
        - Données auteur imbriquées (évite requête supplémentaire)
        - Compteurs précalculés (comments_count)
        - Dates formatées ISO
        """
        return {
            'id': self.id,
            'title': self.title,
            'summary': self.summary,
            'content': self.content,           # ATTENTION : peut être lourd pour listes
            'image_url': self.image_url,
            'category': self.category.value,   # String, pas objet Enum
            'tags': self.tags or [],           # Liste vide si NULL
            'views': self.views,
            'likes_count': self.likes_count,
            'is_published': self.is_published,
            'featured': self.featured,
            'author': {                        # Objet auteur imbriqué
                'id': self.author.id,
                'username': self.author.username,
                'avatar_url': self.author.avatar_url,
                'rank': self.author.rank.display_name,
                'rank_emoji': self.author.rank.emoji
            },
            'comments_count': self.comments.count(),  # Requête COUNT()
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    def to_dict_summary(self):
        """
        VERSION ALLÉGÉE POUR LISTES D'ARTICLES
        
        POURQUOI MÉTHODE SÉPARÉE ?
        - Performance : évite charger contenu complet dans listes
        - Bande passante : moins de données transférées
        - UX : chargement plus rapide des pages index
        
        QUAND UTILISER ?
        - Page d'accueil articles
        - Résultats de recherche
        - Archives par catégorie
        """
        return {
            'id': self.id,
            'title': self.title,
            'summary': self.summary,
            'image_url': self.image_url,
            'category': self.category.value,
            'tags': self.tags or [],
            'views': self.views,
            'likes_count': self.likes_count,
            'author': {
                'username': self.author.username,
                'avatar_url': self.author.avatar_url,
                'rank_emoji': self.author.rank.emoji
            },
            'comments_count': self.comments.count(),
            'created_at': self.created_at.isoformat()
        }