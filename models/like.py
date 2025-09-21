# ============================================================================
# models/like.py - SYSTÈME DE LIKES POUR COMMENTAIRES
# ============================================================================

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Like(db.Model):
    """
    SYSTÈME DE LIKES POUR COMMENTAIRES
    
    FONCTIONNALITÉS :
    - Association user/comment pour likes
    - Horodatage pour analytics
    - Support futur pour likes sur autres contenus
    """
    
    __tablename__ = 'likes'
    
    # ========== CLÉS PRIMAIRES COMPOSITES ==========
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    # Premier élément de la clé composite
    # UTILISATEUR : qui a liké
    
    comment_id = db.Column(db.Integer, db.ForeignKey('comments.id'), primary_key=True)
    # Second élément de la clé composite
    # COMMENTAIRE : qui est liké
    # COMPOSITE : un utilisateur ne peut liker qu'une fois
    
    # ========== HORODATAGE ==========
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # USAGE : analytics, tri par popularité récente
    
    # ========== RELATIONS ==========
    user = db.relationship('User', backref=db.backref('likes', lazy='dynamic'))
    # Accès bidirectionnel :
    # - Like.user : utilisateur qui a liké
    # - User.likes : tous les likes de l'utilisateur
    
    comment = db.relationship('Comment', backref=db.backref('likes', lazy='dynamic'))
    # Accès bidirectionnel :
    # - Like.comment : commentaire liké
    # - Comment.likes : tous les likes du commentaire