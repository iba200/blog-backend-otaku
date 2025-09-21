# ============================================================================
# 11. run.py - SCRIPT DÉMARRAGE AVEC CLI COMMANDS
# ============================================================================

import os
import click
from flask.cli import with_appcontext
from app import create_app
from models import db
from models.user import User
from models.article import Article
from models.forum import Topic, Reply
from models.comment import Comment

# Création app avec config environnement
config_name = os.getenv('FLASK_CONFIG', 'development')
app = create_app(config_name)

@app.shell_context_processor
def make_shell_context():
    """
    CONTEXTE SHELL FLASK
    
    USAGE : flask shell
    EFFET : importe automatiquement modèles
    """
    return {
        'db': db,
        'User': User,
        'Article': Article,
        'Topic': Topic,
        'Reply': Reply,
        'Comment': Comment
    }

@app.cli.command()
@with_appcontext
def init_db():
    """
    COMMANDE : flask init-db
    
    ACTIONS :
    - Crée toutes les tables
    - Données de test optionnelles
    """
    click.echo('Création des tables...')
    db.create_all()
    click.echo('Base de données initialisée! ✅')

@app.cli.command()
@with_appcontext
def seed_db():
    """
    COMMANDE : flask seed-db
    
    DONNÉES DE TEST POUR DÉVELOPPEMENT
    """
    click.echo('Ajout données de test...')
    
    # UTILISATEURS TEST
    admin = User(username='admin', email='admin@otaku.com')
    admin.set_password('admin123')
    admin.points = 15000  # Rang Hokage
    
    user1 = User(username='animefan', email='fan@otaku.com')
    user1.set_password('test123')
    user1.points = 1200   # Elite Warrior
    
    db.session.add(admin)
    db.session.add(user1)
    db.session.commit()
    
    # ARTICLES TEST
    from models.article import ArticleCategory
    article1 = Article(
        title="Top 10 Anime Automne 2024",
        summary="Les anime les plus attendus de cette saison",
        content="Contenu détaillé de l'article...",
        category=ArticleCategory.ANIME,
        tags=["anime", "2024", "top10"],
        author_id=admin.id,
        featured=True
    )
    
    db.session.add(article1)
    db.session.commit()
    
    click.echo('Données de test ajoutées! 🎉')

if __name__ == '__main__':
    # DÉVELOPPEMENT : python run.py
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)