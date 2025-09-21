
# ============================================================================
# 2. models/user.py - MODÈLE UTILISATEUR AVEC SYSTÈME DE RANGS
# ============================================================================

from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from enum import Enum
from models import db

class UserRank(Enum):
    """
    ENUM POUR LES RANGS UTILISATEURS
    
    POURQUOI ENUM AU LIEU DE STRING ?
    - Type safety : impossible de créer un rang invalide
    - Autocomplete dans l'IDE
    - Centralisation des valeurs possibles
    - Facilite les migrations si on change les noms
    
    STRUCTURE : (nom_affiché, emoji, points_minimum)
    POURQUOI CETTE STRUCTURE ?
    - nom_affiché : pour l'affichage frontend
    - emoji : gamification visuelle (inspire des anime)  
    - points_minimum : logique de progression automatique
    
    ALTERNATIVES :
    - Table séparée RankModel (plus flexible, plus complexe)
    - Dictionnaire Python (moins type-safe)
    - Hardcodé dans le frontend (logique dispersée)
    """
    
    NEWBIE = ("Newbie", "👶", 0)
    OTAKU = ("Otaku", "🎌", 100)
    OTAKU_MASTER = ("Otaku Master", "🎭", 500) 
    ELITE_WARRIOR = ("Elite Warrior", "⚔️", 1000)
    KAWAII_MASTER = ("Kawaii Master", "🌸", 2500)
    SUPER_SAIYAN = ("Super Saiyan", "⚡", 5000)
    HOKAGE = ("Hokage", "🔥", 10000)
    
    def __init__(self, display_name, emoji, min_points):
        """
        CONSTRUCTEUR PERSONNALISÉ POUR ENUM
        POURQUOI ? Permet d'associer plusieurs valeurs à chaque entrée
        """
        self.display_name = display_name  # Nom pour affichage UI
        self.emoji = emoji                # Icône thématique anime/manga  
        self.min_points = min_points      # Seuil pour débloquer ce rang

class User(db.Model):
    """
    MODÈLE UTILISATEUR PRINCIPAL
    
    CHOIX DE DESIGN :
    - Héritage de db.Model : pattern SQLAlchemy standard
    - __tablename__ explicite : contrôle du nom de table
    - Relations lazy : optimisation des requêtes
    """
    
    __tablename__ = 'users'
    # POURQUOI __tablename__ ?
    # Par défaut SQLAlchemy utilise le nom de classe (User → user)
    # Explicit is better than implicit (Zen of Python)
    
    # ========== COLONNES PRINCIPALES ==========
    id = db.Column(db.Integer, primary_key=True)
    # PRIMARY KEY auto-increment, clé de référence pour toutes les relations
    # POURQUOI Integer ? Simple, performance, compatibilité
    # ALTERNATIVES : UUID (distribué), String (lisible)
    
    username = db.Column(db.String(50), unique=True, nullable=False)
    # UNIQUE : évite les doublons, indexé automatiquement
    # nullable=False : validation base de données (sécurité)
    # String(50) : limite raisonnable, évite les abus
    
    email = db.Column(db.String(120), unique=True, nullable=False)
    # 120 caractères : limite RFC 5321 pour emails (320 mais 120 pratique)
    # UNIQUE : un email = un compte (authentification)
    
    password_hash = db.Column(db.String(255), nullable=False)
    # POURQUOI HASH ET PAS PASSWORD ?
    # Sécurité : jamais stocker mot de passe en clair
    # 255 : taille max des hash bcrypt/scrypt avec salt
    # ALTERNATIVES : separate salt column, stronger hashing
    
    # ========== PROFIL UTILISATEUR ==========
    avatar_url = db.Column(db.String(255))
    cover_image_url = db.Column(db.String(255))
    # nullable=True par défaut : optionnel
    # String(255) : URLs peuvent être longues (CDN, query params)
    # ALTERNATIVES : stocker fichiers localement, service externe
    
    bio = db.Column(db.Text)
    # Text : longueur illimitée pour description personnelle
    # POURQUOI Text VS String ? Flexibilité, pas de limite arbitraire
    
    location = db.Column(db.String(100))
    website = db.Column(db.String(255))
    # Champs optionnels profil, String suffisant
    
    # ========== GAMIFICATION ==========
    points = db.Column(db.Integer, default=0)
    level = db.Column(db.Integer, default=1)
    # POURQUOI GAMIFICATION ?
    # - Engagement utilisateur (inspiration Reddit/Discord)
    # - Motivation à contribuer (articles, comments)
    # - Hiérarchie communautaire naturelle
    # DEFAULT : valeurs par défaut pour nouveaux utilisateurs
    
    # ========== TIMESTAMPS ==========
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
    
    # POURQUOI datetime.utcnow ET PAS .now() ?
    # UTC : standard international, évite problèmes timezone
    # utcnow : fonction reference, pas valeur fixe à la définition
    # onupdate : automatique à chaque UPDATE SQL
    
    # ========== RELATIONS ==========
    # LAZY LOADING : optimisation, charge relations seulement si accédées
    
    articles = db.relationship('Article', backref='author', lazy='dynamic')
    # backref : Article.author pointe vers User automatiquement  
    # lazy='dynamic' : retourne query object, pas tous les objets
    # POURQUOI ? Un user peut avoir 100+ articles, pas besoin de tous les charger
    
    topics = db.relationship('Topic', backref='author', lazy='dynamic')
    comments = db.relationship('Comment', backref='author', lazy='dynamic')
    # Pattern identique pour toutes les relations "user has many X"
    
    # ========== MÉTHODES DE SÉCURITÉ ==========
    def set_password(self, password):
        """
        HASH LE MOT DE PASSE AVEC WERKZEUG
        
        POURQUOI WERKZEUG ?
        - Inclus avec Flask, pas de dépendance supplémentaire
        - Utilise PBKDF2 (sécurisé, standard)
        - Salt automatique (évite rainbow tables)
        
        ALTERNATIVES :
        - bcrypt (plus lent, très sécurisé)
        - argon2 (gagnant compétition crypto, plus récent)
        """
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """
        VÉRIFIE MOT DE PASSE CONTRE HASH STOCKÉ
        Return: bool - True si correct
        """
        return check_password_hash(self.password_hash, password)
    
    # ========== PROPRIÉTÉS CALCULÉES ==========
    @property
    def rank(self):
        """
        CALCULE LE RANG BASÉ SUR LES POINTS
        
        POURQUOI @property ?
        - Accès comme attribut : user.rank au lieu de user.get_rank()
        - Toujours à jour (recalculé à chaque accès)
        - Pas stocké en base (évite incohérences)
        
        LOGIQUE :
        - Trie rangs par points décroissants
        - Retourne le premier rang où user a assez de points
        - Fallback : NEWBIE si aucun rang atteint
        """
        for rank in sorted(UserRank, key=lambda x: x.min_points, reverse=True):
            if self.points >= rank.min_points:
                return rank
        return UserRank.NEWBIE
    
    @property
    def articles_count(self):
        """COMPTE LES ARTICLES DE L'UTILISATEUR"""
        return self.articles.count()
        # .count() : requête SQL COUNT efficace, pas de chargement objets
    
    @property 
    def topics_count(self):
        """COMPTE LES TOPICS FORUM DE L'UTILISATEUR"""
        return self.topics.count()
    
    # ========== SÉRIALISATION JSON ==========
    def to_dict(self):
        """
        CONVERTIT L'OBJET USER EN DICTIONNAIRE POUR API
        
        POURQUOI CETTE MÉTHODE ?
        - JSONify ne peut pas sérialiser objets SQLAlchemy directement
        - Contrôle exact des champs exposés (sécurité)
        - Format standardisé pour frontend
        
        ALTERNATIVES :
        - Marshmallow (sérialisation avancée)
        - dataclasses (Python 3.7+)
        - Manuel dans les routes (répétitif)
        """
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,           # ATTENTION : sensible, peut-être retirer
            'avatar_url': self.avatar_url,
            'cover_image_url': self.cover_image_url,
            'bio': self.bio,
            'location': self.location,
            'website': self.website,
            'points': self.points,
            'level': self.level,
            'rank': {                      # Objet imbriqué pour le rang
                'name': self.rank.display_name,
                'emoji': self.rank.emoji,
                'min_points': self.rank.min_points
            },
            'stats': {                     # Statistiques calculées
                'articles': self.articles_count,
                'topics': self.topics_count
            },
            'created_at': self.created_at.isoformat(),  # Format ISO standard
            'last_seen': self.last_seen.isoformat()
        }
        # POURQUOI .isoformat() ?
        # Format standard ISO 8601 : "2024-12-07T14:30:00"
        # Compatible JSON, parsing facile côté client
