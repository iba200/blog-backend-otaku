"""
Initialisation des modèles et instance SQLAlchemy partagée
"""
from flask_sqlalchemy import SQLAlchemy

# Instance SQLAlchemy partagée par tous les modèles
db = SQLAlchemy()
