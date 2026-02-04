from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages

def secure_navigation_required(allowed_paths=None):
    """
    Vérifie que l'utilisateur vient d'une page autorisée
    et n'a pas copié-collé l'URL directement
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # Vérifier le referer (d'où vient l'utilisateur)
            referer = request.META.get('HTTP_REFERER', '')
            
            # Si pas de referer ou referer externe
            if not referer or request.get_host() not in referer:
                messages.error(request, "❌ Accès non autorisé. Veuillez naviguer via le menu.")
                return redirect('tableau_de_bord')
            
            # Si des chemins spécifiques sont requis
            if allowed_paths:
                if not any(path in referer for path in allowed_paths):
                    messages.error(request, "❌ Navigation invalide. Utilisez le menu de navigation.")
                    return redirect('tableau_de_bord')
            
            return view_func(request, *args, **kwargs)
        
        return wrapper
    return decorator