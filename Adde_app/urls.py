# Adde_app/urls.py (Votre fichier urls.py principal du projet)

from django.contrib import admin
from django.urls import path, include
from django.views.generic.base import RedirectView # Importez RedirectView
from annonces import views

urlpatterns = [
    # Chemin standard pour l'administration Django
    path('admin/', admin.site.urls),
    
    # 🌟 CORRECTION : Redirection de l'URL racine (/) vers la page de CONNEXION
    # La connexion redirigera l'utilisateur vers le tableau de bord une fois authentifié.
    path('', RedirectView.as_view(pattern_name='connexion', permanent=False)),
    
    # INCLUSION DE L'APPLICATION DE GESTION DES RÉCLAMATIONS
    path('reclamations/', include('annonces.urls')),
    path('accounts/', include('django.contrib.auth.urls')),
    
    
    path('api/', include('annonces.api_urls')),  # <-- IMPORTANT !

    
]