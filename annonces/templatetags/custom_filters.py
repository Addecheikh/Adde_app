from django import template
from collections.abc import Iterable

register = template.Library()

@register.filter(name='dict_key')
def dict_key(dictionary, key):
    """Permet d'accéder à la valeur d'un dictionnaire par une clé variable."""
    # Utilise .get() pour retourner None (ou 0 si default est appliqué dans le template)
    # si la clé n'existe pas, au lieu de lever une KeyError.
    return dictionary.get(key)


@register.filter(name='filter_by_status')
def filter_by_status(queryset, status_value):
    """
    Filtre une QuerySet (ou toute liste/iterable d'objets) par leur attribut 'statut'.
    Utilisation dans le template: {{ reclamations|filter_by_status:statut_value|length }}
    """
    if not isinstance(queryset, Iterable):
        # Pour éviter une erreur si 'reclamations' n'est pas itérable.
        return []
        
    # Le filtre vérifie l'attribut 'statut' de chaque objet.
    return [
        item for item in queryset if getattr(item, 'statut', None) == status_value
    ]