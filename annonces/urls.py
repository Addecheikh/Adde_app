# annonces/urls.py

from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    # =============================================
    # 🌐 URLS PUBLIQUES (Sans authentification)
    # =============================================
    
    # Page d'accueil / Vérification patient
    path('', views.soumission_reclamation, name='verifier_patient'),
    
    # Page de soumission de réclamation
    path('soumission/', views.soumission_reclamation, name='soumettre_reclamation'),
    
    # Page de confirmation après soumission
    path('confirmation/', views.confirmation_reclamation, name='confirmation_reclamation'),
    
    # Historique public (sans login)
    path('historique-public/', views.historique_public, name='historique_public'),
    
    # Notifications SMS (sans login)
    path('notifications/', views.notifications_patient, name='notifications_patient'),
    
    
    # =============================================
    # 🔐 AUTHENTIFICATION
    # =============================================
    
    # Connexion personnalisée (vue sécurisée)
    path('connexion/', views.connexion, name='connexion'),
    
    # Déconnexion sécurisée (POST uniquement)
    path('accounts/logout/', views.logout_view, name='logout'),
    
    # API pour vérifier la session (appelée par JavaScript)
    path('check-session/', views.check_session, name='check_session'),
    
    # Génération de token de navigation
    path('generate-nav-token/', views.generate_nav_token, name='generate_nav_token'),
    
    
    # =============================================
    # 🛡️ URLS PROTÉGÉES (Authentification requise)
    # =============================================
    
    # Tableau de bord principal
    path('tableau-de-bord/', views.tableau_de_bord, name='tableau_de_bord'),
    
    # Gestion d'une réclamation
    path('gestion/<int:pk>/', views.gerer_reclamation, name='gerer_reclamation'),
    
    # Statistiques générales
    path('reclamations/statistiques/', views.tableau_de_bord_statistiques, name='tableau_de_bord_statistiques'),
    
    # Statistiques par département
    path('departements/statistiques/', views.statistiques_departements, name='statistiques_departements'),
    
    # Gestion des patients
    path('patients/', views.gestion_patients, name='gestion_patients'),
    path('patients/<int:pk>/', views.detail_patient, name='detail_patient'),
    path('patients/<int:pk>/modifier/', views.modifier_patient, name='modifier_patient'),
    
    # Support
    path('support/', views.support, name='support'),
    
    # Dashboard IA
    path('ia/dashboard/', views.dashboard_ia, name='dashboard_ia'),
    path('ia/entrainer/', views.entrainer_modele_ia, name='entrainer_modele_ia'),
    
    # Historique patient (avec login)
    path('historique/', views.historique_patient, name='historique_patient'),
    
    
    # =============================================
    # 🎯 NOUVELLES URLS PL/pgSQL (Module 1)
    # =============================================
    
    # Dashboard PL/pgSQL principal
    path('dashboard-plpgsql/', views.dashboard_plpgsql, name='dashboard_plpgsql'),
    
    # Créer une réclamation (PL/pgSQL)
    path('creer-reclamation-plpgsql/', views.creer_reclamation_plpgsql, name='creer_reclamation_plpgsql'),
    
    # Traiter une réclamation (PL/pgSQL)
    path('traiter-reclamation-plpgsql/<int:reclamation_id>/', views.traiter_reclamation_plpgsql, name='traiter_reclamation_plpgsql'),
    
    # Calculer délai d'une réclamation
    path('delai-reclamation/<int:reclamation_id>/', views.calculer_delai_reclamation, name='calculer_delai_reclamation'),
    
    # Statistiques département (PL/pgSQL)
    path('stats-departement-plpgsql/<int:departement_id>/', views.stats_departement_plpgsql, name='stats_departement_plpgsql'),
    
    # Réclamations en retard
    path('reclamations-en-retard/', views.reclamations_en_retard_plpgsql, name='reclamations_en_retard_plpgsql'),
    
    
    # =============================================
    # 🔌 API JSON (pour AJAX / Frontend)
    # =============================================
    
    # API: Stats département
    path('api/stats-departement/<int:departement_id>/', views.api_stats_departement, name='api_stats_departement'),
    
    # API: Réclamations en retard
    path('api/reclamations-retard/', views.api_reclamations_retard, name='api_reclamations_retard'),
    
    # API: Calcul délai
    path('api/delai/<int:reclamation_id>/', views.api_delai_reclamation, name='api_delai_reclamation'),
    
    
    # =============================================
    # 🧪 PAGE DE TEST (Développement uniquement)
    # =============================================
    
    # Test des fonctions PL/pgSQL
    path('test-plpgsql/', views.test_fonctions_plpgsql, name='test_fonctions_plpgsql'),


    path('api/stats/dashboard/', views.dashboard_stats, name='dashboard_stats_api'),
    path('api/auth/login/', views.api_login, name='api_login'),








]