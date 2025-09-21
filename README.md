# 🎌 Otaku Forum API

API backend pour la communauté Otaku avec système de blog, forum et gamification.

## 📚 Fonctionnalités

- 🔐 **Authentification JWT**

  - Inscription et connexion
  - Refresh token
  - Protection des routes

- 👤 **Système Utilisateurs**

  - Rangs otaku gamifiés
  - Points d'expérience
  - Profils personnalisables
  - Classement communautaire

- 📝 **Articles Blog**

  - Catégories (Anime, Manga, etc.)
  - Articles mis en avant
  - Système de likes
  - Recherche et filtrage

- 🗨️ **Forum**

  - Topics par catégories
  - Système de réponses
  - Compteurs de vues
  - Tri par popularité

- 💬 **Commentaires**
  - Structure hiérarchique
  - Réponses imbriquées
  - Likes sur commentaires

## 🚀 Installation

1. **Cloner le projet**

   ```bash
   git clone https://github.com/iba200/otaku-forum-api.git
   cd otaku-forum-api
   ```

2. **Créer un environnement virtuel**

   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # ou
   .\venv\Scripts\activate  # Windows
   ```

3. **Installer les dépendances**

   ```bash
   pip install -r requirements.txt
   ```

4. **Configuration**

   ```bash
   cp .env.example .env
   # Éditer .env avec vos valeurs
   ```

5. **Initialiser la base de données**
   ```bash
   flask init-db
   flask seed-db  # Optionnel: ajoute des données de test
   ```

## 💻 Développement

1. **Lancer le serveur**

   ```bash
   python run.py
   ```

   L'API sera disponible sur `http://localhost:5000`

2. **Exécuter les tests**
   ```bash
   pytest
   ```

## 📖 Documentation API

### Auth

- `POST /api/v1/auth/register` - Inscription
- `POST /api/v1/auth/login` - Connexion
- `POST /api/v1/auth/refresh` - Refresh token
- `GET /api/v1/auth/me` - Profil utilisateur connecté

### Users

- `GET /api/v1/users` - Liste des utilisateurs
- `GET /api/v1/users/<id>` - Détails utilisateur
- `PUT /api/v1/users/<id>` - Mise à jour profil
- `GET /api/v1/users/ranking` - Classement

### Articles

- `GET /api/v1/articles` - Liste des articles
- `POST /api/v1/articles` - Créer article
- `GET /api/v1/articles/<id>` - Détails article
- `PUT /api/v1/articles/<id>` - Modifier article
- `DELETE /api/v1/articles/<id>` - Supprimer article
- `POST /api/v1/articles/<id>/like` - Liker article

### Forum

- `GET /api/v1/forum/topics` - Liste des topics
- `POST /api/v1/forum/topics` - Créer topic
- `GET /api/v1/forum/topics/<id>` - Détails topic
- `POST /api/v1/forum/topics/<id>/reply` - Répondre

### Comments

- `POST /api/v1/comments` - Créer commentaire
- `GET /api/v1/comments/article/<id>` - Commentaires d'article
- `POST /api/v1/comments/<id>/reply` - Répondre à un commentaire

## 🏗️ Structure du Projet

```
📦 backend/
├── 📄 app.py                    # Factory pattern + config
├── 📄 config.py                 # Configuration par environnement
├── 📄 run.py                    # Démarrage + CLI commands
├── 📁 models/                   # Modèles SQLAlchemy
├── 📁 api/                      # Routes API
├── 📁 utils/                    # Utilitaires
├── 📁 tests/                    # Tests unitaires
└── 📁 migrations/               # Migrations Alembic
```

## 🔧 Technologies

- **Flask** - Framework web
- **SQLAlchemy** - ORM
- **Flask-JWT-Extended** - Authentification JWT
- **Flask-Migrate** - Migrations DB
- **Pytest** - Tests unitaires

## 📝 Contribution

1. Fork le projet
2. Créer une branche (`git checkout -b feature/amazing-feature`)
3. Commit les changements (`git commit -m 'Add amazing feature'`)
4. Push sur la branche (`git push origin feature/amazing-feature`)
5. Ouvrir une Pull Request

## 📄 Licence

Distribué sous la licence MIT. Voir `LICENSE` pour plus d'informations.
