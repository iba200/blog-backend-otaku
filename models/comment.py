# ============================================================================
# 6. models/comment.py - COMMENTAIRES HIÉRARCHIQUES ARTICLES + FORUM
# ============================================================================

from datetime import datetime
from models import db

class Comment(db.Model):
    """
    COMMENTAIRES SUR ARTICLES DE BLOG
    
    FONCTIONNALITÉS :
    - Commentaires sur articles
    - Réponses hiérarchiques (threads)
    - Système de likes
    - Relations parent/enfant pour arbre de discussion
    """
    
    __tablename__ = 'comments'
    
    # ========== CONTENU ==========
    id = db.Column(db.Integer, primary_key=True)
    
    content = db.Column(db.Text, nullable=False)
    # Text : commentaires peuvent être longs (analyses, débats)
    # OBLIGATOIRE : commentaire vide n'a pas de sens
    # ALTERNATIVES : limite caractères (ex: 1000) pour encourager concision
    
    likes_count = db.Column(db.Integer, default=0)
    # Système like/upvote
    # DÉNORMALISÉ : performance affichage
    # USAGE : tri par popularité, gamification
    # MAINTENANCE : table Like séparée + trigger/route pour incrémenter
    
    # ========== RELATIONS ==========
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    # Auteur obligatoire : responsabilité, modération
    
    article_id = db.Column(db.Integer, db.ForeignKey('articles.id'), nullable=False)
    # Article commenté (obligatoire)
    # CASCADE : géré dans Article.comments relationship
    
    parent_id = db.Column(db.Integer, db.ForeignKey('comments.id'))
    # HIÉRARCHIE : commentaire parent (optionnel)
    # NULL : commentaire racine (directement sur article)
    # NOT NULL : réponse à un autre commentaire
    # POURQUOI SELF-REFERENCING ?
    # - Threads de discussion naturels
    # - Notifications contextuelles
    # - UI indentée (comme Reddit)
    
    # RELATION HIÉRARCHIQUE
    replies = db.relationship(
        'Comment', 
        backref=db.backref('parent', remote_side=[id]), 
        lazy='dynamic'
    )
    # remote_side=[id] : indique que 'id' est la clé "remote"
    # EFFET : Comment.parent pointe vers le commentaire parent
    # EFFET : Comment.replies liste les réponses enfants
    # lazy='dynamic' : query object pour pagination/filtrage réponses
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # Pas de updated_at : commentaires généralement immutables
    # ALTERNATIVES : allow edit avec tracking, soft delete
    
    def get_depth(self):
        """
        CALCULE PROFONDEUR HIÉRARCHIQUE
        
        USAGE : limitation indentation UI (max 3 niveaux)
        LOGIQUE : remonte la chaîne parent jusqu'à racine
        """
        depth = 0
        current = self.parent
        while current and depth < 10:  # Protection boucle infinie
            depth += 1
            current = current.parent
        return depth
    
    def to_dict(self, include_replies=False):
        """
        SÉRIALISATION AVEC CONTRÔLE RÉCURSION
        
        include_replies : évite récursion infinie dans arbres profonds
        USAGE : False pour listes, True pour thread complet
        """
        result = {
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
            'parent_id': self.parent_id,
            'depth': self.get_depth(),
            'replies_count': self.replies.count(),
            'created_at': self.created_at.isoformat()
        }
        
        if include_replies:
            # RÉCURSION CONTRÔLÉE : max 3 niveaux
            if self.get_depth() < 3:
                result['replies'] = [
                    reply.to_dict(include_replies=True) 
                    for reply in self.replies.order_by(Comment.created_at)
                ]
        
        return result

class ArticleComment(db.Model):
    """
    COMMENTAIRES SUR LES ARTICLES
    
    DIFFÉRENCE AVEC Comment :
    - Plus simple : pas de hiérarchie (forum classique)
    - Performance : topics peuvent avoir 100+ réponses
    - UX : pagination naturelle, ordre chronologique
    """
    
    __tablename__ = 'article_comments'
    
    # ========== CONTENU ==========
    id = db.Column(db.Integer, primary_key=True)
    
    content = db.Column(db.Text, nullable=False)
    # Contenu réponse forum
    
    likes_count = db.Column(db.Integer, default=0)
    # Système upvote pour réponses utiles
    
    # ========== RELATIONS ==========
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    # Auteur réponse
    
    topic_id = db.Column(db.Integer, db.ForeignKey('topics.id'), nullable=False)
    # Topic parent (obligatoire)
    # CASCADE : géré dans Topic.replies relationship
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """SÉRIALISATION SIMPLE (PAS DE RÉCURSION)"""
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
            'created_at': self.created_at.isoformat()
        }