from django.shortcuts import redirect
from django.contrib import messages

class SecureNavigationMiddleware:
    """
    Middleware simple et efficace qui bloque l'accès direct
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        print("🔒 SecureNavigationMiddleware SIMPLE chargé !")
        
        self.protected_paths = [
            '/reclamations/departements/statistiques/',
            '/reclamations/patients/',
            '/reclamations/ia/dashboard/',
            '/reclamations/reclamations/statistiques/',
            '/reclamations/support/',
            '/reclamations/patient/',
            '/reclamations/gerer/',
        ]
    
    def __call__(self, request):
        # ✅ IMPORTANT: Exclure les URLs API de la vérification
        if request.path.startswith('/api/'):
            return self.get_response(request)
        
        if request.user.is_authenticated:
            current_path = request.path
            
            # Vérifier si page protégée
            is_protected = any(current_path.startswith(p) for p in self.protected_paths)
            
            if is_protected:
                # Vérifier le referer
                referer = request.META.get('HTTP_REFERER', '')
                
                # Accepter UNIQUEMENT si le referer contient le même domaine
                if not referer or request.get_host() not in referer:
                    messages.error(request, "🚫 Accès direct bloqué. Utilisez le menu.")
                    return redirect('tableau_de_bord')
                
                # Bloquer si le referer est exactement la même page (= copié-collé et F5)
                from urllib.parse import urlparse
                referer_path = urlparse(referer).path
                
                # Si on vient de la même page = copié-collé puis F5
                if referer_path == current_path:
                    # Vérifier si c'est un vrai rechargement ou un accès direct
                    if not request.session.get('last_valid_page'):
                        messages.error(request, "🚫 Navigation invalide détectée.")
                        return redirect('tableau_de_bord')
                
                # Enregistrer cette page comme validée
                request.session['last_valid_page'] = current_path
        
        response = self.get_response(request)
        return response