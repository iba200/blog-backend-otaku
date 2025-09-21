# ============================================================================
# 5. models/forum.py - MODÈLES FORUM AVEC CATÉGORIES THÉMATIQUES
# ============================================================================

from datetime import datetime
from enum import Enum
from models import db

class ForumCategory(Enum):
    """
    CATÉGORIES FORUM AVEC METADATA VISUELLE
    
    DESIGN CHOICE : Triple (name, emoji, color)
    POURQUOI CETTE STRUCTURE ?
    - name : valeur enum pour logique backend
    - emoji : différenciation visuelle rapide
    - color : cohérence avec palette design frontend
    
    COULEURS CHOISIES :
    - Correspondent à votre design system neon
    - Chaque catégorie a sa couleur unique
    - Format hex pour compatibilité CSS
    """
    ANIME = ("Anime", "📺", "#3B82F6")       # Bleu électrique
    MANGA = ("Manga", "📚", "#EF4444")       # Rouge neon
    GAMING = ("Gaming", "🎮", "#8B5CF6")     # Violet
    COSPLAY = ("Cosplay", "🎭", "#06B6D4")   # Cyan
    CULTURE = ("Culture", "🎌", "#F59E0B")   # Jaune neon
    GENERAL = ("Général", "🌟", "#10B981")   # Vert
    
    def __init__(self, display_name, emoji, color):
        """
        CONSTRUCTEUR ENUM PERSONNALISÉ
        Permet d'associer plusieurs valeurs à chaque entrée
        """
        self.display_name = display_name  # Nom affiché frontend
        self.emoji = emoji               # Icône thématique
        self.color = color              # Couleur hex pour UI

class Topic(db.Model):
    """
    TOPIC DE DISCUSSION FORUM
    
    FONCTIONNALITÉS :
    - Titre et contenu initial
    - Catégorisation thématique
    - Statistiques d'engagement (vues, réponses)
    - États spéciaux (épinglé, verrouillé, hot)
    - Tracking activité pour tri
    """
    
    __tablename__ = 'topics'
    
    # ========== CONTENU PRINCIPAL ==========
    id = db.Column(db.Integer, primary_key=True)
    
    title = db.Column(db.String(200), nullable=False)
    # Limite 200 : encourage titres concis et informatifs
    # RÉFÉRENCE : Reddit limite ~300, Discord ~100, compromis à 200
    
    content = db.Column(db.Text, nullable=False)
    # Premier message du topic, peut être long (guide, question détaillée)
    # POURQUOI OBLIGATOIRE ? Topic sans contenu initial n'a pas de sens
    
    # ========== CATÉGORISATION ==========
    category = db.Column(db.Enum(ForumCategory), nullable=False)
    # ENUM : garantit catégorie valide
    # OBLIGATOIRE : aide navigation et modération
    # USAGE : filtrage, couleurs UI, permissions spécialisées
    
    # ========== STATISTIQUES ==========
    views = db.Column(db.Integer, default=0)
    # Compteur vues topic
    # INCRÉMENTÉ : à chaque GET /api/v1/forum/topics/:id
    # USAGE : tri par popularité, analytics engagement
    
    replies_count = db.Column(db.Integer, default=0)
    # Compteur réponses (dénormalisé)
    # POURQUOI DÉNORMALISER ?
    # - Performance : évite COUNT(replies) à chaque affichage liste
    # - UX : tri par activité sans requête complexe
    # MAINTENANCE : +1 à chaque Reply créée, -1 si supprimée
    
    # ========== ÉTATS SPÉCIAUX ==========
    is_pinned = db.Column(db.Boolean, default=False)
    # Topic épinglé en haut des listes
    # USAGE : annonces, règles, topics importants
    # QUI PEUT ÉPINGLER ? Modérateurs/admins seulement
    
    is_locked = db.Column(db.Boolean, default=False)
    # Topic verrouillé (lecture seule)
    # USAGE : modération, fermeture débats, archives
    # EFFET : empêche nouvelles réponses
    
    is_hot = db.Column(db.Boolean, default=False)
    # Topic "chaud" (beaucoup d'activité récente)
    # CALCUL : automatique basé sur replies/temps
    # CRITÈRES : 10+ réponses dernières 24h, ou logique custom
    # USAGE : badge visuel, tri par tendance
    
    # ========== RELATIONS ==========
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    # Créateur du topic
    # POURQUOI OBLIGATOIRE ? Responsabilité, modération, crédits
    
    replies = db.relationship('Reply', backref='topic', lazy='dynamic', cascade='all, delete-orphan')
    # lazy='dynamic' : performance pour topics avec 100+ réponses
    # cascade : si topic supprimé, supprime toutes ses réponses
    # LOGIQUE : réponses orphelines n'ont pas de sens
    
    # ========== TIMESTAMPS ==========
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_activity = db.Column(db.DateTime, default=datetime.utcnow)
    
    # last_activity séparé de updated_at
    # POURQUOI ?
    # - updated_at : modification topic lui-même (titre, contenu)
    # - last_activity : dernière réponse ajoutée (pour tri)
    # USAGE : tri "Most Recent Activity" classique forums
    # MISE À JOUR : à chaque nouvelle Reply
    
    def update_activity(self):
        """
        MET À JOUR TIMESTAMP DERNIÈRE ACTIVITÉ
        
        APPELÉ QUAND :
        - Nouvelle réponse ajoutée
        - Réponse modifiée (optionnel)
        
        POURQUOI MÉTHODE SÉPARÉE ?
        - Réutilisable depuis différentes routes
        - Logique centralisée
        - Facile à modifier (ex: ajouter logique is_hot)
        """
        self.last_activity = datetime.utcnow()
        
        # OPTIONNEL : calcul automatique is_hot
        # recent_replies = self.replies.filter(
        #     Reply.created_at > datetime.utcnow() - timedelta(days=1)
        # ).count()
        # self.is_hot = recent_replies >= 5
    
    def to_dict(self):
        """SÉRIALISATION COMPLÈTE TOPIC"""
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'category': {                      # Objet complet catégorie
                'name': self.category.name,    # Enum name (ANIME)
                'display_name': self.category.display_name,  # "Anime"
                'emoji': self.category.emoji,  # "📺"
                'color': self.category.color   # "#3B82F6"
            },
            'views': self.views,
            'replies_count': self.replies_count,
            'is_pinned': self.is_pinned,
            'is_locked': self.is_locked,
            'is_hot': self.is_hot,
            'author': {
                'id': self.author.id,
                'username': self.author.username,
                'avatar_url': self.author.avatar_url,
                'rank': self.author.rank.display_name,
                'rank_emoji': self.author.rank.emoji
            },
            'created_at': self.created_at.isoformat(),
            'last_activity': self.last_activity.isoformat()
        }


class Reply(db.Model):
    """
    RÉPONSES AUX TOPICS DU FORUM
    
    FONCTIONNALITÉS :
    - Contenu de la réponse
    - Système de likes
    - Relation avec Topic parent
    - Tracking activité pour tri
    """
    
    __tablename__ = 'replies'
    
    # ========== CONTENU PRINCIPAL ==========
    id = db.Column(db.Integer, primary_key=True)
    
    content = db.Column(db.Text, nullable=False)
    # Text : réponses peuvent être longues (analyses, débats)
    # OBLIGATOIRE : réponse vide n'a pas de sens
    
    likes_count = db.Column(db.Integer, default=0)
    # Système like/upvote
    # DÉNORMALISÉ : performance affichage
    # USAGE : tri par popularité, gamification
    # MAINTENANCE : table Like séparée + trigger/route pour incrémenter
    
    # ========== RELATIONS ==========
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    # Auteur obligatoire : responsabilité, modération
    author = db.relationship('User', backref=db.backref('replies', lazy='dynamic'))
    
    topic_id = db.Column(db.Integer, db.ForeignKey('topics.id'), nullable=False)
    # Topic parent (obligatoire)
    # CASCADE : géré dans Topic.replies relationship
    
    # ========== ÉTATS DE MODÉRATION ==========
    is_hidden = db.Column(db.Boolean, default=False)
    # Cache la réponse sans la supprimer
    # USAGE : modération temporaire
    
    moderation_reason = db.Column(db.String(200))
    # Raison de modération si caché
    # NULL si pas modéré
    
    is_flagged = db.Column(db.Boolean, default=False)
    # Signalé pour révision
    # USAGE : file d'attente modération
    
    flag_reason = db.Column(db.String(200))
    # Raison du signalement
    
    # ========== TIMESTAMPS ==========
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, **kwargs):
        """
        CONSTRUCTEUR PERSONNALISÉ
        Met à jour les compteurs et timestamps
        """
        super(Reply, self).__init__(**kwargs)
        if self.topic:
            self.topic.replies_count += 1
            self.topic.update_activity()
    
    def to_dict(self):
        """SÉRIALISATION COMPLÈTE RÉPONSE"""
        return {
            'id': self.id,
            'content': self.content,
            'likes_count': self.likes_count,
            'author': {
                'id': self.author.id,
                'username': self.author.username,
                'avatar_url': self.author.avatar_url,
                'rank': self.author.rank.display_name,
                'rank_emoji': self.author.rank.emoji
            },
            'topic_id': self.topic_id,
            'is_hidden': self.is_hidden,
            'moderation_reason': self.moderation_reason if self.is_hidden else None,
            'is_flagged': self.is_flagged,
            'flag_reason': self.flag_reason if self.is_flagged else None,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }