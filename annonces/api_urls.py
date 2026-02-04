# api_urls.py - Routes API pour Flutter

from django.urls import path

from . import test_api

from . import api_views

app_name = 'api'

urlpatterns = [
    # ============================================
    # AUTHENTIFICATION
    # ============================================


    path('test/', test_api.test_api, name='api_test'),

    path('departements/', test_api.test_departements, name='api_departements'),

    path('patients/verify/', test_api.test_verify_patient, name='api_verify_patient'),

    path('reclamations/create/', test_api.test_create_reclamation, name='api_create_reclamation'),



    path('auth/login/', api_views.api_login, name='api_login'),
    path('auth/logout/', api_views.api_logout, name='api_logout'),
    path('auth/check/', api_views.api_check_auth, name='api_check_auth'),
    
    # ============================================
    # PATIENT (PUBLIC)
    # ============================================
    path('patients/verify/', api_views.api_verify_patient, name='api_verify_patient'),
    path('patients/<int:patient_id>/reclamations/', api_views.api_patient_reclamations, name='api_patient_reclamations'),
    
    # ============================================
    # RÉCLAMATIONS
    # ============================================
    # Public
    path('reclamations/create/', api_views.api_create_reclamation, name='api_create_reclamation'),
    path('reclamations/<int:reclamation_id>/', api_views.api_reclamation_detail, name='api_reclamation_detail'),
    
    # Personnel (sécurisé)
    path('reclamations/', api_views.api_all_reclamations, name='api_all_reclamations'),
    path('reclamations/<int:reclamation_id>/update/', api_views.api_update_reclamation, name='api_update_reclamation'),
    path('reclamations/<int:reclamation_id>/comment/', api_views.api_add_comment, name='api_add_comment'),
    
    # ============================================
    # STATISTIQUES (Personnel)
    # ============================================
    path('stats/dashboard/', api_views.api_dashboard_stats, name='api_dashboard_stats'),
    
    # ============================================
    # DÉPARTEMENTS
    # ============================================
    path('departements/', api_views.api_departements, name='api_departements'),
]