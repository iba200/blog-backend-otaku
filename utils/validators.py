from models.forum import ForumCategory

def validate_forum_topic(data, update=False):
    """
    Valide les données d'un topic de forum
    
    Args:
        data (dict): Données à valider
        update (bool): True si c'est une mise à jour (certains champs optionnels)
        
    Returns:
        bool: True si les données sont valides
    """
    # Si c'est une création, tous les champs sont requis
    if not update:
        required_fields = ['title', 'content', 'category']
        if not all(field in data for field in required_fields):
            return False
            
    # Validation du titre si présent
    if 'title' in data:
        title = data.get('title')
        if not isinstance(title, str) or len(title) < 3 or len(title) > 200:
            return False
            
    # Validation du contenu si présent
    if 'content' in data:
        content = data.get('content')
        if not isinstance(content, str) or len(content) < 10:
            return False
            
    # Validation de la catégorie si présente
    if 'category' in data:
        category = data.get('category', '').upper()
        if category not in ForumCategory.__members__:
            return False
            
    # Validation des champs booléens si présents
    for field in ['is_pinned', 'is_locked']:
        if field in data and not isinstance(data[field], bool):
            return False
            
    return True

def validate_user_data(data, update=False):
    """
    Valide les données utilisateur
    
    Args:
        data (dict): Données à valider
        update (bool): True si c'est une mise à jour
        
    Returns:
        bool: True si les données sont valides
    """
    if not update:
        required_fields = ['username', 'email', 'password']
        if not all(field in data for field in required_fields):
            return False
    
    # Validation du nom d'utilisateur si présent
    if 'username' in data:
        username = data.get('username')
        if not isinstance(username, str) or len(username) < 3 or len(username) > 50:
            return False
            
    # Validation de l'email si présent
    if 'email' in data:
        email = data.get('email')
        if not isinstance(email, str) or '@' not in email or len(email) > 120:
            return False
            
    # Validation du mot de passe si présent
    if 'password' in data:
        password = data.get('password')
        if not isinstance(password, str) or len(password) < 8:
            return False
            
    return True

def sanitize_html(content):
    """
    Nettoie le contenu HTML pour éviter les XSS
    Garde uniquement les balises autorisées
    
    Args:
        content (str): Contenu HTML à nettoyer
        
    Returns:
        str: Contenu HTML nettoyé
    """
    # TODO: Implémenter avec bleach ou une autre lib de sanitization
    # Pour l'instant, on retire tout le HTML
    import re
    return re.sub(r'<[^>]*>', '', content)
