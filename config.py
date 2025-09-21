# ============================================================================
# 10. config.py - CONFIGURATION CENTRALISÉE PAR ENVIRONNEMENT
# ============================================================================

import os
from datetime import timedelta

class Config:
    """
    CONFIGURATION DE BASE
    
    PATTERN : classe par environnement
    AVANTAGE : configuration typée, validation, héritage
    """
    
    # ========== SÉCURITÉ ==========
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-change-in-production'
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-change-in-production'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    
    # ========== BASE DE DONNÉES ==========
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_RECORD_QUERIES = True  # Debug performance
    
    # ========== PAGINATION ==========
    ARTICLES_PER_PAGE = 10
    USERS_PER_PAGE = 20
    TOPICS_PER_PAGE = 15
    
    # ========== GAMIFICATION ==========
    POINTS_ARTICLE = 50
    POINTS_TOPIC = 20
    POINTS_REPLY = 5
    POINTS_LIKE = 1

class DevelopmentConfig(Config):
    """CONFIGURATION DÉVELOPPEMENT"""
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get('DEV_DATABASE_URL') or \
        'sqlite:///' + os.path.join(os.path.abspath(os.path.dirname(__file__)), 'otaku_forum_dev.db')

class TestingConfig(Config):
    """CONFIGURATION TESTS"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'  # Base en mémoire
    WTF_CSRF_ENABLED = False  # Désactive CSRF pour tests

class ProductionConfig(Config):
    """CONFIGURATION PRODUCTION"""
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'postgresql://user:pass@localhost/otaku_forum'
    
    # SÉCURITÉ PRODUCTION
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)  # Plus court
    SQLALCHEMY_RECORD_QUERIES = False  # Performance

# DICTIONNAIRE CONFIGURATIONS
config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}