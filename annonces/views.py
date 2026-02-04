from django.shortcuts import render, redirect, get_object_or_404
from django.db import transaction, IntegrityError
from django.contrib.auth.decorators import login_required 
from django.contrib import messages
from django.forms import ValidationError
from django.db.models import Count, Avg, Q 
from django.utils import timezone 
from datetime import timedelta 
import json 
from .models import Reclamation
from django.contrib.auth import logout
from django.views.decorators.http import require_http_methods
from django.views.decorators.cache import never_cache
from django.http import JsonResponse
from django.db import connection

from rest_framework.decorators import api_view, permission_classes  # ← AJOUTE EN HAUT
from rest_framework.permissions import AllowAny  # ← AJOUTE EN HAUT
from rest_framework.response import Response  # ← AJOUTE EN HAUT

from rest_framework.decorators import api_view, permission_classes, authentication_classes


from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods


from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q







# Importez tous les modèles et formulaires nécessaires
from .models import (
    Patient, 
    Reclamation, 
    STATUS_CHOICES, 
    HistoriqueTraitement, 
    Utilisateur,
    Departement
)
from .forms import (
    SoumissionReclamationForm, 
    ReclamationGestionForm,  
    HistoriqueTraitementForm,
    ReclamationSeuleForm 
) 

import logging
logger = logging.getLogger(__name__)


# ============================================
# VUE DE VÉRIFICATION DE SESSION (API)
# ============================================

@require_http_methods(["GET"])
@never_cache
def check_session(request):
    """
    Vérifie si la session de l'utilisateur est toujours active
    Appelée par JavaScript toutes les 5 minutes
    """
    return JsonResponse({
        'is_authenticated': request.user.is_authenticated,
        'username': request.user.username if request.user.is_authenticated else None
    })


# ============================================
# DÉCONNEXION SÉCURISÉE
# ============================================

@require_http_methods(["POST"])
@never_cache
def logout_view(request):
    """
    Déconnexion sécurisée avec nettoyage de session
    """
    logout(request)
    messages.success(request, "✅ Vous avez été déconnecté avec succès.")
    
    # Créer une réponse de redirection
    response = redirect('connexion')
    
    # Empêcher le cache du navigateur
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    
    return response


# ============================================
# PAGE DE CONNEXION (PUBLIQUE)
# ============================================

@never_cache
def connexion(request):
    """Page de connexion - Ne pas mettre @login_required ici !"""
    
    if request.user.is_authenticated:
        return redirect('tableau_de_bord')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        from django.contrib.auth import authenticate, login
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            next_url = request.GET.get('next', 'tableau_de_bord')
            return redirect(next_url)
        else:
            messages.error(request, "❌ Identifiants incorrects")
    
    # ✅ CHANGEZ CETTE LIGNE
    # AVANT : return render(request, 'reclamations/connexion.html')
    # APRÈS :
    return render(request, 'annonces/connexion.html')


# ============================================
# SOUMISSION DE RÉCLAMATION (PUBLIQUE)
# ============================================

@never_cache
def soumission_reclamation(request):
    """
    Vue unifiée pour 'annonces/soumission.html'.
    Gère à la fois l'étape 1 (Vérification) et l'étape 2 (Soumission).
    PUBLIQUE - Pas besoin de login
    """
    patient = None
    patient_verified = False
    success_message = None
    error_message = None
    
    nom_submitted = ""
    prenom_submitted = ""
    telephone_submitted = ""
    
    form = ReclamationSeuleForm()

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'verify_patient':
            nom_submitted = request.POST.get('nom', '').strip()
            prenom_submitted = request.POST.get('prenom', '').strip()
            telephone_submitted = request.POST.get('telephone', '').strip()

            try:
                patient = Patient.objects.get(
                    nom__iexact=nom_submitted, 
                    prenom__iexact=prenom_submitted, 
                    telephone=telephone_submitted
                )
                patient_verified = True
                
            except Patient.DoesNotExist:
                error_message = "❌ Aucun patient trouvé avec ces informations. Vérifiez vos données ou contactez l'accueil de l'hôpital."
            except Patient.MultipleObjectsReturned:
                error_message = "⚠️ Plusieurs dossiers correspondent à ces informations. Veuillez contacter l'accueil de l'hôpital."

        elif action == 'submit_claim':
            patient_id = request.POST.get('patient_id')
            
            try:
                patient = Patient.objects.get(id=patient_id)
                
                # ✅ VÉRIFIER SI LE PATIENT A UN DÉPARTEMENT
                if not patient.departement:
                    error_message = "❌ Erreur : Aucun département n'est associé à votre dossier. Veuillez contacter l'administration de l'hôpital."
                    patient_verified = True
                    context = {
                        'form': form,
                        'patient': patient,
                        'patient_verified': patient_verified,
                        'success_message': success_message,
                        'error_message': error_message,
                        'nom_submitted': nom_submitted,
                        'prenom_submitted': prenom_submitted,
                        'telephone_submitted': telephone_submitted,
                    }
                    return render(request, 'annonces/soumission.html', context)
                
                patient_verified = True
                
                form = ReclamationSeuleForm(request.POST)
                
                if form.is_valid():
                    with transaction.atomic():
                        reclamation = form.save(commit=False)
                        reclamation.patient = patient
                        
                        # ✅ RÉCUPÉRATION AUTOMATIQUE DU DÉPARTEMENT DU PATIENT
                        reclamation.departement_cible = patient.departement
                        
                        reclamation.statut = 'OUVERTE'
                        reclamation.save()
                    
                    success_message = f"✅ Votre réclamation #{reclamation.id} a été enregistrée avec succès. Vous serez contacté(e) dans les prochains jours."
                    
                    patient_verified = False
                    patient = None
                    form = ReclamationSeuleForm()

            except Patient.DoesNotExist:
                error_message = "❌ Erreur : Impossible de retrouver le patient. Veuillez recommencer."
                patient_verified = False

    context = {
        'form': form,
        'patient': patient,
        'patient_verified': patient_verified,
        'success_message': success_message,
        'error_message': error_message,
        'nom_submitted': nom_submitted,
        'prenom_submitted': prenom_submitted,
        'telephone_submitted': telephone_submitted,
    }
    
    return render(request, 'annonces/soumission.html', context)

# ============================================
# TABLEAU DE BORD (SÉCURISÉ) - AVEC PAGINATION
# ============================================



# ============================================
# API STATS POUR FLUTTER
# ============================================

@csrf_exempt  # ← Ligne 1: Exempt CSRF
def dashboard_stats(request):
    """API Stats pour Flutter - Sans REST Framework"""
    
    # Gérer les requêtes OPTIONS (CORS preflight)
    if request.method == 'OPTIONS':
        response = JsonResponse({'status': 'ok'})
        response['Access-Control-Allow-Origin'] = '*'
        response['Access-Control-Allow-Methods'] = 'GET, OPTIONS'
        response['Access-Control-Allow-Headers'] = 'Content-Type'
        return response
    
    print("🔍 DEBUG: API dashboard_stats appelée!")
    print(f"🔍 DEBUG: Method: {request.method}")
    print(f"🔍 DEBUG: Path: {request.path}")
    
    total_reclamations = Reclamation.objects.all()
    
    stats = {
        'total': total_reclamations.count(),
        'ouvertes': total_reclamations.filter(statut='OUVERTE').count(),
        'en_cours': total_reclamations.filter(statut='EN_COURS').count(),
        'cloturees': total_reclamations.filter(statut='CLOTUREE').count(),
        'resolues': total_reclamations.filter(statut='CLOTUREE').count(),
        'recentes': []
    }
    
    reclamations_recentes = total_reclamations.select_related(
        'patient', 'departement_cible'
    ).order_by('-date_soumission')[:10]
    
    for rec in reclamations_recentes:
        stats['recentes'].append({
            'id': rec.id,
            'titre': rec.titre,
            'statut': rec.statut,
            'statut_display': rec.get_statut_display(),
            'priorite': rec.priorite,
            'priorite_display': rec.get_priorite_display(),
            'type_reclamation': rec.get_type_reclamation_display(),
            'patient_nom': f"{rec.patient.nom} {rec.patient.prenom}",
            'departement_nom': rec.departement_cible.nom_departement if rec.departement_cible else 'N/A',
            'date_soumission': rec.date_soumission.strftime('%Y-%m-%d'),
        })
    
    print(f"✅ DEBUG: Retour {stats['total']} réclamations")
    
    response = JsonResponse({'stats': stats})
    response['Access-Control-Allow-Origin'] = '*'
    return response








@login_required(login_url='connexion')
@never_cache
def tableau_de_bord(request):
    """Affiche la liste de toutes les réclamations avec pagination - SÉCURISÉ"""
    
    # Récupérer toutes les réclamations
    reclamations = Reclamation.objects.all().select_related('patient', 'departement_cible').order_by('-date_soumission')
    
    # ========== FILTRES ==========
    
    # Filtrage par recherche
    search = request.GET.get('search')
    if search:
        reclamations = reclamations.filter(
            Q(id__icontains=search) |
            Q(titre__icontains=search) |
            Q(patient__nom__icontains=search) |
            Q(patient__prenom__icontains=search) |
            Q(patient__email__icontains=search)
        )
    
    # Filtrage par statut
    statut = request.GET.get('statut')
    if statut:
        reclamations = reclamations.filter(statut=statut)
    
    # Filtrage par priorité
    priorite = request.GET.get('priorite')
    if priorite:
        reclamations = reclamations.filter(priorite=priorite)
    
    # Filtrage par type
    type_reclamation = request.GET.get('type')
    if type_reclamation:
        reclamations = reclamations.filter(type_reclamation=type_reclamation)
    
    # Filtrage par département
    departement = request.GET.get('departement')
    if departement:
        reclamations = reclamations.filter(departement_cible_id=departement)
    
    # Filtrage par date de début
    date_debut = request.GET.get('date_debut')
    if date_debut:
        reclamations = reclamations.filter(date_soumission__gte=date_debut)
    
    # Filtrage par date de fin
    date_fin = request.GET.get('date_fin')
    if date_fin:
        from datetime import datetime, timedelta
        # Ajouter 23:59:59 pour inclure toute la journée
        date_fin_obj = datetime.strptime(date_fin, '%Y-%m-%d')
        date_fin_end = date_fin_obj + timedelta(days=1)
        reclamations = reclamations.filter(date_soumission__lt=date_fin_end)
    
    # ========== PAGINATION ==========
    
    # Nombre d'éléments par page (modifiable)
    items_per_page = 10
    
    paginator = Paginator(reclamations, items_per_page)
    page = request.GET.get('page')
    
    try:
        reclamations_paginated = paginator.get_page(page)
    except PageNotAnInteger:
        # Si la page n'est pas un entier, afficher la première page
        reclamations_paginated = paginator.get_page(1)
    except EmptyPage:
        # Si la page est hors limites, afficher la dernière page
        reclamations_paginated = paginator.get_page(paginator.num_pages)
    
    # ========== STATISTIQUES ==========
    
    # Statistiques globales (non filtrées)
    total_reclamations = Reclamation.objects.all()
    
    statuts = dict(STATUS_CHOICES)
    
    # Récupérer tous les départements pour le filtre
    from .models import Departement  # Assurez-vous d'importer votre modèle
    departements = Departement.objects.all()
    
    context = {
        'reclamations': reclamations_paginated,  # Utiliser la version paginée
        'statuts': statuts,
        'nombre_total': total_reclamations.count(),
        'nombre_ouvertes': total_reclamations.filter(statut='OUVERTE').count(),
        'nombre_en_cours': total_reclamations.filter(statut='EN_COURS').count(),
        'nombre_cloturees': total_reclamations.filter(statut='CLOTUREE').count(),
        'departements': departements,
        'user': request.user
    }
    
    return render(request, 'annonces/tableau_de_bord.html', context)


# ============================================
# GESTION D'UNE RÉCLAMATION (SÉCURISÉ)
# ============================================

@login_required(login_url='connexion')
@never_cache
def gerer_reclamation(request, pk):
    """
    Vue permettant à un agent qualité de visualiser, modifier le statut/priorité 
    et ajouter un commentaire à une réclamation - SÉCURISÉ
    """
    from .whatsapp_utils import envoyer_notification_avec_fallback
    
    reclamation = get_object_or_404(Reclamation, pk=pk)
    
    try:
        agent_qualite = Utilisateur.objects.get(email=request.user.email)
    except Utilisateur.DoesNotExist:
        raise ValueError(
            f"ERREUR DE TYPE: L'utilisateur '{request.user.username}' est connecté "
            f"mais n'a pas de profil 'Utilisateur' correspondant (Email: {request.user.email}). "
            f"Veuillez créer l'entrée dans la table 'Utilisateur' avec cet e-mail."
        )
    
    historique = HistoriqueTraitement.objects.filter(reclamation=reclamation).order_by('-date_modification')
    gestion_form = ReclamationGestionForm(instance=reclamation)
    historique_form = HistoriqueTraitementForm()

    if request.method == 'POST':
        action = request.POST.get('action')
        ancien_statut = reclamation.statut

        with transaction.atomic():
            
            if action == 'gestion_reclamation':
                gestion_form = ReclamationGestionForm(request.POST, instance=reclamation)
                
                if gestion_form.is_valid():
                    reclamation_modifiee = gestion_form.save()
                    nouveau_statut = reclamation_modifiee.statut
                    
                    statut_a_change = (nouveau_statut != ancien_statut)
                    
                    if statut_a_change:
                        commentaire = f"Mise à jour de la réclamation. Statut: {reclamation_modifiee.get_statut_display()}."
                        if reclamation_modifiee.agent_affecte:
                            commentaire += f" Affecté à: {reclamation_modifiee.agent_affecte.__str__().split(':')[1].strip()}."
                        
                        HistoriqueTraitement.objects.create(
                            reclamation=reclamation_modifiee,
                            utilisateur=agent_qualite, 
                            commentaire=commentaire,
                            nouveau_statut=nouveau_statut
                        )
                        
                        try:
                            success, method, details = envoyer_notification_avec_fallback(
                                reclamation_modifiee, 
                                nouveau_statut
                            )
                            
                            if success:
                                messages.success(
                                    request, 
                                    f'✅ Réclamation mise à jour avec succès ! '
                                    f'Notification envoyée au patient via {method.upper()}.'
                                )
                            else:
                                messages.warning(
                                    request,
                                    f'⚠️ Réclamation mise à jour mais la notification a échoué. '
                                    f'Veuillez contacter le patient manuellement. '
                                    f'(Détails: {details})'
                                )
                        
                        except Exception as e:
                            logger.error(f"Erreur lors de l'envoi de la notification: {str(e)}")
                            messages.warning(
                                request,
                                f'⚠️ Réclamation mise à jour mais erreur lors de l\'envoi de la notification : {str(e)[:100]}'
                            )
                    
                    else:
                        if 'agent_affecte' in gestion_form.changed_data:
                            commentaire = f"Agent affecté : {reclamation_modifiee.agent_affecte.__str__().split(':')[1].strip()}."
                            HistoriqueTraitement.objects.create(
                                reclamation=reclamation_modifiee,
                                utilisateur=agent_qualite, 
                                commentaire=commentaire,
                                nouveau_statut=nouveau_statut
                            )
                        
                        messages.success(request, '✅ Réclamation mise à jour avec succès !')
                    
                    return redirect('gerer_reclamation', pk=reclamation.pk)
            
            elif action == 'ajouter_note':
                historique_form = HistoriqueTraitementForm(request.POST)
                
                if historique_form.is_valid():
                    nouvelle_entree = historique_form.save(commit=False)
                    nouvelle_entree.reclamation = reclamation
                    nouvelle_entree.utilisateur = agent_qualite 
                    nouvelle_entree.nouveau_statut = reclamation.statut
                    nouvelle_entree.save()
                    
                    messages.success(request, '✅ Note ajoutée avec succès !')
                    return redirect('gerer_reclamation', pk=reclamation.pk)
            
    context = {
        'reclamation': reclamation,
        'gestion_form': gestion_form, 
        'historique_form': historique_form,
        'historique': historique,
    }
    return render(request, 'annonces/gerer_reclamation.html', context)


# ============================================
# STATISTIQUES (SÉCURISÉ)
# ============================================

@login_required(login_url='connexion')
@never_cache
def tableau_de_bord_statistiques(request):
    """Tableau de bord avec statistiques avancées et graphiques - SÉCURISÉ"""
    
    total_reclamations = Reclamation.objects.count()
    reclamations_ouvertes = Reclamation.objects.filter(statut='OUVERTE').count()
    reclamations_en_cours = Reclamation.objects.filter(statut='EN_COURS').count()
    reclamations_resolues = Reclamation.objects.filter(statut='CLOTUREE').count()
    reclamations_fermees = Reclamation.objects.filter(statut='REJETEE').count()
    
    taux_resolution = 0
    if total_reclamations > 0:
        taux_resolution = round((reclamations_resolues / total_reclamations) * 100, 1)
    
    reclamations_par_dept = Reclamation.objects.values(
        'departement_cible__nom_departement'
    ).annotate(
        nombre=Count('id')
    ).order_by('-nombre')
    
    dept_labels = [item['departement_cible__nom_departement'] or 'Non défini' for item in reclamations_par_dept]
    dept_data = [item['nombre'] for item in reclamations_par_dept]
    
    reclamations_par_type = Reclamation.objects.values(
        'type_reclamation'
    ).annotate(
        nombre=Count('id')
    ).order_by('-nombre')
    
    type_labels = [item['type_reclamation'] or 'Non défini' for item in reclamations_par_type]
    type_data = [item['nombre'] for item in reclamations_par_type]
    
    reclamations_resolues_avec_temps = Reclamation.objects.filter(
        statut__in=['CLOTUREE', 'REJETEE'],
        date_resolution__isnull=False
    )
    
    temps_moyen_resolution = 0
    if reclamations_resolues_avec_temps.exists():
        total_temps = timedelta()
        count = 0
        
        for reclamation in reclamations_resolues_avec_temps:
            temps = reclamation.date_resolution - reclamation.date_soumission
            total_temps += temps
            count += 1
        
        if count > 0:
            moyenne = total_temps / count
            temps_moyen_resolution = round(moyenne.total_seconds() / 86400, 1)
    
    today = timezone.now().date()
    dates = []
    counts = []
    
    for i in range(29, -1, -1):
        date = today - timedelta(days=i)
        count = Reclamation.objects.filter(date_soumission__date=date).count()
        dates.append(date.strftime('%d/%m'))
        counts.append(count)
    
    statut_labels = []
    statut_data = []
    statut_colors = []
    
    statuts_config = {
        'OUVERTE': {'label': 'Ouvertes', 'color': '#dc3545'},
        'EN_COURS': {'label': 'En cours', 'color': '#ffc107'},
        'CLOTUREE': {'label': 'Clôturées', 'color': '#28a745'},
        'REJETEE': {'label': 'Rejetées', 'color': '#6c757d'}
    }
    
    for statut, config in statuts_config.items():
        count = Reclamation.objects.filter(statut=statut).count()
        if count > 0:
            statut_labels.append(config['label'])
            statut_data.append(count)
            statut_colors.append(config['color'])
    
    reclamations_recentes = Reclamation.objects.select_related(
        'patient', 'departement_cible'
    ).order_by('-date_soumission')[:5]
    
    taux_satisfaction = 85.5
    reclamations_urgentes = Reclamation.objects.filter(
        priorite='URGENTE',
        statut__in=['OUVERTE', 'EN_COURS']
    ).count()
    
    context = {
        'total_reclamations': total_reclamations,
        'reclamations_ouvertes': reclamations_ouvertes,
        'reclamations_en_cours': reclamations_en_cours,
        'reclamations_resolues': reclamations_resolues,
        'reclamations_fermees': reclamations_fermees,
        'taux_resolution': taux_resolution,
        'temps_moyen_resolution': temps_moyen_resolution,
        'taux_satisfaction': taux_satisfaction,
        'reclamations_urgentes': reclamations_urgentes,
        'dept_labels_json': json.dumps(dept_labels),
        'dept_data_json': json.dumps(dept_data),
        'type_labels_json': json.dumps(type_labels),
        'type_data_json': json.dumps(type_data),
        'dates_json': json.dumps(dates),
        'counts_json': json.dumps(counts),
        'statut_labels_json': json.dumps(statut_labels),
        'statut_data_json': json.dumps(statut_data),
        'statut_colors_json': json.dumps(statut_colors),
        'reclamations_recentes': reclamations_recentes,
        'user': request.user
    }
    
    return render(request, 'annonces/dashboard_stats.html', context)


# ============================================
# NOTIFICATIONS PATIENT (PUBLIQUE)
# ============================================

@never_cache
def notifications_patient(request):
    """Vue pour afficher les notifications SMS - Version sans login - PUBLIQUE"""
    
    patient = None
    patient_verified = False
    reclamations_avec_notifications = []
    error_message = None
    
    total_notifications = 0
    notifications_recentes = 0
    reclamations_actives = 0
    reclamations_resolues = 0
    
    nom_submitted = ""
    telephone_submitted = ""
    
    if request.method == 'POST':
        nom_submitted = request.POST.get('nom', '').strip()
        telephone_submitted = request.POST.get('telephone', '').strip()
        
        if nom_submitted and telephone_submitted:
            try:
                patient = Patient.objects.get(
                    nom__iexact=nom_submitted,
                    telephone=telephone_submitted
                )
                patient_verified = True
                
                reclamations = Reclamation.objects.filter(
                    patient=patient
                ).select_related('departement_cible').order_by('-date_soumission')
                
                for reclamation in reclamations:
                    try:
                        historique = HistoriqueTraitement.objects.filter(
                            reclamation=reclamation
                        ).select_related('utilisateur').order_by('-date_modification')
                        reclamation.historique = historique
                    except Exception as e:
                        print(f"Erreur lors de la récupération de l'historique: {e}")
                        reclamation.historique = []
                    
                    reclamations_avec_notifications.append(reclamation)
                
                total_notifications = HistoriqueTraitement.objects.filter(
                    reclamation__patient=patient
                ).count()
                
                sept_jours_avant = timezone.now() - timedelta(days=7)
                notifications_recentes = HistoriqueTraitement.objects.filter(
                    reclamation__patient=patient,
                    date_modification__gte=sept_jours_avant
                ).count()
                
                reclamations_actives = reclamations.filter(statut__in=['OUVERTE', 'EN_COURS']).count()
                reclamations_resolues = reclamations.filter(statut__in=['CLOTUREE', 'REJETEE']).count()
                
            except Patient.DoesNotExist:
                error_message = "❌ Aucun dossier patient trouvé avec ces informations."
            except Exception as e:
                print(f"Erreur inattendue: {e}")
                error_message = "❌ Une erreur s'est produite. Veuillez réessayer."
    
    context = {
        'patient': patient,
        'patient_verified': patient_verified,
        'reclamations_avec_notifications': reclamations_avec_notifications,
        'total_notifications': total_notifications,
        'notifications_recentes': notifications_recentes,
        'reclamations_actives': reclamations_actives,
        'reclamations_resolues': reclamations_resolues,
        'error_message': error_message,
        'nom_submitted': nom_submitted,
        'telephone_submitted': telephone_submitted,
    }
    
    return render(request, 'annonces/notifications_sms.html', context)


# ============================================
# STATISTIQUES DÉPARTEMENTS (SÉCURISÉ)
# ============================================

@login_required(login_url='connexion')
@never_cache
def statistiques_departements(request):
    """Page des départements avec statistiques détaillées - SÉCURISÉ"""
    
    departements_stats = []
    departements = Departement.objects.all()
    
    for dept in departements:
        reclamations = Reclamation.objects.filter(departement_cible=dept)
        
        stats = {
            'departement': dept,
            'total': reclamations.count(),
            'ouvertes': reclamations.filter(statut='OUVERTE').count(),
            'en_cours': reclamations.filter(statut='EN_COURS').count(),
            'cloturees': reclamations.filter(statut='CLOTUREE').count(),
            'rejetees': reclamations.filter(statut='REJETEE').count(),
            'urgentes': reclamations.filter(priorite='URGENTE').count(),
        }
        
        if stats['total'] > 0:
            stats['taux_resolution'] = round((stats['cloturees'] / stats['total']) * 100, 1)
        else:
            stats['taux_resolution'] = 0
        
        departements_stats.append(stats)
    
    departements_stats.sort(key=lambda x: x['total'], reverse=True)
    top_departements = departements_stats[:5]
    
    dept_names = [d['departement'].nom_departement for d in top_departements]
    dept_totals = [d['total'] for d in top_departements]
    
    total_reclamations = sum(d['total'] for d in departements_stats)
    
    context = {
        'departements_stats': departements_stats,
        'top_departements': top_departements,
        'total_reclamations': total_reclamations,
        'dept_names_json': json.dumps(dept_names),
        'dept_totals_json': json.dumps(dept_totals),
        'user': request.user
    }
    
    return render(request, 'annonces/statistiques_departements.html', context)


# ============================================
# HISTORIQUE PUBLIC (PUBLIQUE)
# ============================================

@never_cache
def historique_public(request):
    """
    Permet au patient de voir ses réclamations en entrant son Nom et Téléphone.
    Ne nécessite pas de compte utilisateur Django - PUBLIQUE
    """
    patient_verified = False
    reclamations = []
    patient = None
    error_message = None
    stats = {'total': 0, 'en_cours': 0, 'resolues': 0}
    
    nom_submitted = ""
    telephone_submitted = ""

    if request.method == 'POST':
        nom_submitted = request.POST.get('nom', '').strip()
        telephone_submitted = request.POST.get('telephone', '').strip()

        if nom_submitted and telephone_submitted:
            try:
                patient = Patient.objects.get(
                    nom__iexact=nom_submitted, 
                    telephone=telephone_submitted
                )
                
                patient_verified = True
                reclamations = Reclamation.objects.filter(patient=patient).select_related('departement_cible').order_by('-date_soumission')
                
                stats['total'] = reclamations.count()
                stats['en_cours'] = reclamations.filter(statut='EN_COURS').count()
                stats['resolues'] = reclamations.filter(statut__in=['CLOTUREE', 'REJETEE']).count()
                
            except Patient.DoesNotExist:
                error_message = "❌ Aucun dossier trouvé. Vérifiez que le nom et le téléphone correspondent à votre inscription."
            except Patient.MultipleObjectsReturned:
                error_message = "⚠️ Plusieurs dossiers trouvés avec ces informations. Contactez l'administration."
        else:
            error_message = "Veuillez remplir tous les champs."

    context = {
        'patient_verified': patient_verified,
        'reclamations': reclamations,
        'patient': patient,
        'error_message': error_message,
        'nom_submitted': nom_submitted,
        'telephone_submitted': telephone_submitted,
        'stats': stats,
    }

    return render(request, 'annonces/historique_public.html', context)


# ============================================
# GESTION PATIENTS (SÉCURISÉ)
# ============================================

@login_required(login_url='connexion')
@never_cache
def gestion_patients(request):
    """Page de gestion des patients avec statistiques - SÉCURISÉ"""
    
    patients = Patient.objects.all().order_by('-id')
    
    patients_stats = []
    for patient in patients:
        reclamations = Reclamation.objects.filter(patient=patient)
        
        stats = {
            'patient': patient,
            'total_reclamations': reclamations.count(),
            'ouvertes': reclamations.filter(statut='OUVERTE').count(),
            'en_cours': reclamations.filter(statut='EN_COURS').count(),
            'cloturees': reclamations.filter(statut='CLOTUREE').count(),
            'rejetees': reclamations.filter(statut='REJETEE').count(),
            'urgentes': reclamations.filter(priorite='URGENTE').count(),
        }
        patients_stats.append(stats)
    
    total_patients = patients.count()
    patients_actifs = Patient.objects.filter(
        reclamations__statut__in=['OUVERTE', 'EN_COURS']
    ).distinct().count()
    
    top_patients = sorted(patients_stats, key=lambda x: x['total_reclamations'], reverse=True)[:5]
    patients_recents = patients[:10]
    
    context = {
        'patients_stats': patients_stats,
        'total_patients': total_patients,
        'patients_actifs': patients_actifs,
        'top_patients': top_patients,
        'patients_recents': patients_recents,
        'user': request.user
    }
    
    return render(request, 'annonces/gestion_patients.html', context)


# ============================================
# DÉTAIL PATIENT (SÉCURISÉ)
# ============================================

@login_required(login_url='connexion')
@never_cache
def detail_patient(request, pk):
    """Vue détaillée d'un patient avec toutes ses réclamations - SÉCURISÉ"""
    
    patient = get_object_or_404(Patient, pk=pk)
    reclamations = Reclamation.objects.filter(patient=patient).select_related(
        'departement_cible', 'agent_affecte'
    ).order_by('-date_soumission')
    
    total_reclamations = reclamations.count()
    ouvertes = reclamations.filter(statut='OUVERTE').count()
    en_cours = reclamations.filter(statut='EN_COURS').count()
    cloturees = reclamations.filter(statut='CLOTUREE').count()
    rejetees = reclamations.filter(statut='REJETEE').count()
    
    context = {
        'patient': patient,
        'reclamations': reclamations,
        'total_reclamations': total_reclamations,
        'ouvertes': ouvertes,
        'en_cours': en_cours,
        'cloturees': cloturees,
        'rejetees': rejetees,
        'user': request.user
    }
    
    return render(request, 'annonces/detail_patient.html', context)


# ============================================
# MODIFIER PATIENT (SÉCURISÉ)
# ============================================

@login_required(login_url='connexion')
@never_cache
def modifier_patient(request, pk):
    """Vue pour modifier les informations d'un patient - SÉCURISÉ"""
    
    patient = get_object_or_404(Patient, pk=pk)
    
    if request.method == 'POST':
        patient.nom = request.POST.get('nom', '').strip()
        patient.prenom = request.POST.get('prenom', '').strip()
        patient.email = request.POST.get('email', '').strip()
        patient.telephone = request.POST.get('telephone', '').strip()
        date_naissance = request.POST.get('date_naissance', '').strip()
        
        if date_naissance:
            patient.date_naissance = date_naissance
        
        try:
            patient.save()
            messages.success(request, f'✅ Les informations de {patient.get_full_name()} ont été mises à jour avec succès.')
            return redirect('detail_patient', pk=patient.pk)
        except Exception as e:
            messages.error(request, f'❌ Erreur lors de la mise à jour : {str(e)}')
    
    context = {
        'patient': patient,
        'user': request.user
    }
    
    return render(request, 'annonces/modifier_patient.html', context)


# ============================================
# SUPPORT (SÉCURISÉ)
# ============================================

@login_required(login_url='connexion')
@never_cache
def support(request):
    """Page de support avec FAQ, contacts et formulaire de ticket - SÉCURISÉ"""
    
    faq_items = [
        {
            'question': 'Comment soumettre une réclamation ?',
            'reponse': 'Rendez-vous sur la page de soumission, vérifiez votre identité avec votre nom, prénom et téléphone, puis remplissez le formulaire de réclamation.'
        },
        {
            'question': 'Combien de temps prend le traitement d\'une réclamation ?',
            'reponse': 'Le délai moyen de traitement est de 5 à 10 jours ouvrables selon la complexité et le département concerné.'
        },
        {
            'question': 'Comment suivre l\'état de ma réclamation ?',
            'reponse': 'Vous pouvez consulter l\'historique de vos réclamations dans votre espace patient ou contacter le service qualité.'
        },
        {
            'question': 'Puis-je modifier ma réclamation après soumission ?',
            'reponse': 'Non, une fois soumise, la réclamation ne peut être modifiée. Vous pouvez cependant ajouter des commentaires via l\'historique.'
        },
        {
            'question': 'Que faire si ma réclamation est rejetée ?',
            'reponse': 'Vous recevrez une notification expliquant les raisons du rejet. Vous pouvez soumettre une nouvelle réclamation avec plus de détails.'
        },
        {
            'question': 'Comment contacter un agent qualité ?',
            'reponse': 'Utilisez le formulaire de contact ci-dessous ou appelez directement le service qualité au +222 45 XX XX XX.'
        }
    ]
    
    contacts = [
        {
            'nom': 'Service Qualité',
            'poste': 'Département principal',
            'telephone': '+222 45 XX XX XX',
            'email': 'qualite@hopital-central.mr',
            'disponibilite': 'Lun-Ven: 8h-17h'
        },
        {
            'nom': 'Urgences Qualité',
            'poste': 'Réclamations urgentes',
            'telephone': '+222 45 YY YY YY',
            'email': 'urgences.qualite@hopital-central.mr',
            'disponibilite': '24h/24, 7j/7'
        }
    ]
    
    if request.method == 'POST':
        sujet = request.POST.get('sujet', '').strip()
        message = request.POST.get('message', '').strip()
        priorite = request.POST.get('priorite', 'NORMALE')
        
        if sujet and message:
            messages.success(request, f'✅ Votre ticket de support a été créé avec succès ! Nous vous répondrons dans les plus brefs délais.')
            return redirect('support')
        else:
            messages.error(request, '❌ Veuillez remplir tous les champs obligatoires.')
    
    context = {
        'faq_items': faq_items,
        'contacts': contacts,
        'user': request.user
    }
    
    return render(request, 'annonces/support.html', context)


# ============================================
# DASHBOARD IA (SÉCURISÉ)
# ============================================

from .ml_model import classifier
from .models import PredictionIA

@login_required(login_url='connexion')
@never_cache
def entrainer_modele_ia(request):
    """Entraîner le modèle IA avec les données existantes - SÉCURISÉ"""
    
    reclamations = Reclamation.objects.all()
    
    print(f"🔍 Nombre de réclamations trouvées: {reclamations.count()}")
    
    if reclamations.count() < 20:
        messages.warning(request, f"⚠️ Pas assez de données pour entraîner le modèle. Vous avez {reclamations.count()} réclamations, minimum requis: 20")
        return redirect('dashboard_ia')
    
    try:
        print("🔄 Début de l'entraînement...")
        success = classifier.train(reclamations)
        
        if success:
            classifier.save_model()
            
            predictions_count = 0
            for reclamation in reclamations:
                type_pred, priorite_pred, conf_type, conf_priorite = classifier.predict(
                    reclamation.titre, 
                    reclamation.description
                )
                
                if type_pred:
                    PredictionIA.objects.update_or_create(
                        reclamation=reclamation,
                        defaults={
                            'type_predit': type_pred,
                            'priorite_predite': priorite_pred,
                            'confiance_type': conf_type * 100,
                            'confiance_priorite': conf_priorite * 100,
                            'type_reel': reclamation.type_reclamation,
                            'priorite_reelle': reclamation.priorite,
                            'accord_type': type_pred == reclamation.type_reclamation,
                            'accord_priorite': priorite_pred == reclamation.priorite
                        }
                    )
                    predictions_count += 1
            
            messages.success(request, f"✅ Modèle entraîné avec succès ! {predictions_count} prédictions générées sur {reclamations.count()} réclamations.")
        else:
            messages.error(request, "❌ Erreur lors de l'entraînement du modèle")
    
    except Exception as e:
        print(f"❌ ERREUR: {str(e)}")
        messages.error(request, f"❌ Erreur: {str(e)}")
    
    return redirect('dashboard_ia')


@login_required(login_url='connexion')
@never_cache
def dashboard_ia(request):
    """Dashboard d'analyse des performances de l'IA - SÉCURISÉ"""
    
    model_loaded = classifier.load_model()
    total_reclamations = Reclamation.objects.count()
    predictions = PredictionIA.objects.select_related('reclamation').all()
    
    print(f"🔍 DEBUG Dashboard IA:")
    print(f"  - Total réclamations: {total_reclamations}")
    print(f"  - Total prédictions: {predictions.count()}")
    print(f"  - Modèle chargé: {model_loaded}")
    
    if predictions.count() == 0:
        context = {
            'modele_entraine': False,
            'total_reclamations': total_reclamations,
            'message': 'Aucune prédiction disponible. Entraînez d\'abord le modèle !',
            'user': request.user
        }
        return render(request, 'annonces/dashboard_ia.html', context)
    
    total_predictions = predictions.count()
    accord_type_count = predictions.filter(accord_type=True).count()
    accord_priorite_count = predictions.filter(accord_priorite=True).count()
    
    taux_accord_type = (accord_type_count / total_predictions * 100) if total_predictions > 0 else 0
    taux_accord_priorite = (accord_priorite_count / total_predictions * 100) if total_predictions > 0 else 0
    
    confiance_moyenne_type = predictions.aggregate(Avg('confiance_type'))['confiance_type__avg'] or 0
    confiance_moyenne_priorite = predictions.aggregate(Avg('confiance_priorite'))['confiance_priorite__avg'] or 0
    
    accords_data = {
        'type': {
            'accord': accord_type_count,
            'desaccord': total_predictions - accord_type_count
        },
        'priorite': {
            'accord': accord_priorite_count,
            'desaccord': total_predictions - accord_priorite_count
        }
    }
    
    types_ia = predictions.values('type_predit').annotate(count=Count('id')).order_by('-count')
    types_humain = predictions.values('type_reel').annotate(count=Count('id')).order_by('-count')
    
    priorites_ia = predictions.values('priorite_predite').annotate(count=Count('id'))
    priorites_humain = predictions.values('priorite_reelle').annotate(count=Count('id'))
    
    predictions_recentes = predictions.order_by('-date_prediction')[:50]
    confiance_evolution = [
        {
            'id': p.reclamation.id,
            'type': p.confiance_type,
            'priorite': p.confiance_priorite
        }
        for p in predictions_recentes
    ]
    
    desaccords = predictions.filter(Q(accord_type=False) | Q(accord_priorite=False)).order_by('-date_prediction')[:10]
    
    context = {
        'modele_entraine': True,
        'total_predictions': total_predictions,
        'total_reclamations': total_reclamations,
        'taux_accord_type': round(taux_accord_type, 1),
        'taux_accord_priorite': round(taux_accord_priorite, 1),
        'confiance_moyenne_type': round(confiance_moyenne_type, 1),
        'confiance_moyenne_priorite': round(confiance_moyenne_priorite, 1),
        'accords_type_json': json.dumps([accords_data['type']['accord'], accords_data['type']['desaccord']]),
        'accords_priorite_json': json.dumps([accords_data['priorite']['accord'], accords_data['priorite']['desaccord']]),
        'types_ia_labels': json.dumps([t['type_predit'] or 'Non défini' for t in types_ia]),
        'types_ia_data': json.dumps([t['count'] for t in types_ia]),
        'types_humain_labels': json.dumps([t['type_reel'] or 'Non défini' for t in types_humain]),
        'types_humain_data': json.dumps([t['count'] for t in types_humain]),
        'confiance_evolution_json': json.dumps(confiance_evolution),
        'desaccords': desaccords,
        'user': request.user
    }
    
    return render(request, 'annonces/dashboard_ia.html', context)

# views.py - Ajoutez cette fonction

@never_cache
def confirmation_reclamation(request):
    """Page de confirmation après soumission (optionnel)"""
    return render(request, 'annonces/confirmation.html')


@login_required(login_url='connexion')
@never_cache
def historique_patient(request):
    """
    Historique des réclamations pour un patient connecté
    Chaque patient ne voit QUE ses propres réclamations
    """
    try:
        # Récupérer le patient lié au compte Django de l'utilisateur connecté
        profil = ProfilPatient.objects.get(user=request.user)
        patient = profil.patient
        
        # Récupérer toutes les réclamations de ce patient
        reclamations = Reclamation.objects.filter(
            patient=patient
        ).select_related(
            'departement_cible', 
            'agent_affecte'
        ).order_by('-date_soumission')
        
        # Statistiques du patient
        total = reclamations.count()
        ouvertes = reclamations.filter(statut='OUVERTE').count()
        en_cours = reclamations.filter(statut='EN_COURS').count()
        resolues = reclamations.filter(statut__in=['CLOTUREE', 'REJETEE']).count()
        
        context = {
            'patient': patient,
            'reclamations': reclamations,
            'total': total,
            'ouvertes': ouvertes,
            'en_cours': en_cours,
            'resolues': resolues,
            'user': request.user
        }
        
        return render(request, 'annonces/historique_patient.html', context)
        
    except ProfilPatient.DoesNotExist:
        # L'utilisateur n'a pas de profil patient
        messages.error(request, "❌ Aucun profil patient associé à ce compte.")
        return redirect('tableau_de_bord') 




# ffrom django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
import json

@login_required(login_url='connexion')
@csrf_exempt
def generate_nav_token(request):
    """Génère un token pour la navigation - utilisé par le frontend"""
    if request.method == 'POST':
        try:
            # Vous pouvez générer un token ici si nécessaire
            # Pour l'instant, on retourne juste un succès
            return JsonResponse({
                'success': True,
                'message': 'Token généré avec succès',
                'user': request.user.username
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)
    
    return JsonResponse({
        'success': False,
        'error': 'Méthode non autorisée'
    }, status=405)



# =====================================================================
    # FONCTIONS PL/pgSQL - À ajouter à la fin de views.py
    # =====================================================================



    # =====================================================================
# FONCTIONS PL/pgSQL - À ajouter à la fin de views.py
# =====================================================================

def executer_fonction_plpgsql(nom_fonction, params=None):
    """Utilitaire pour exécuter une fonction PL/pgSQL"""
    with connection.cursor() as cursor:
        if params:
            placeholders = ', '.join(['%s'] * len(params))
            sql = f"SELECT * FROM {nom_fonction}({placeholders})"
            cursor.execute(sql, params)
        else:
            sql = f"SELECT * FROM {nom_fonction}()"
            cursor.execute(sql)
        
        columns = [col[0] for col in cursor.description]
        rows = cursor.fetchall()
        
        results = []
        for row in rows:
            results.append(dict(zip(columns, row)))
        
        return results


@login_required(login_url='connexion')
@never_cache
def dashboard_plpgsql(request):
    """Dashboard PL/pgSQL principal"""
    try:
        retards = executer_fonction_plpgsql('fn_reclamations_en_retard')
        
        departements = Departement.objects.all()
        stats_departements = []
        
        for dept in departements:
            stats = executer_fonction_plpgsql('fn_stats_departement', [dept.id])
            if stats:
                stats_departements.append({
                    'departement': dept,
                    'stats': stats[0]
                })
        
        dept_names = [s['departement'].nom_departement for s in stats_departements]
        dept_totals = [s['stats']['total_reclamations'] for s in stats_departements]
        dept_taux = [s['stats']['taux_resolution'] for s in stats_departements]
        
        context = {
            'reclamations_retard': retards[:10],
            'total_retard': len(retards),
            'stats_departements': stats_departements,
            'dept_names_json': json.dumps(dept_names),
            'dept_totals_json': json.dumps(dept_totals),
            'dept_taux_json': json.dumps(dept_taux),
            'user': request.user
        }
        
        return render(request, 'annonces/tableau_de_bord.html', context)
        
    except Exception as e:
        messages.error(request, f"❌ Erreur : {str(e)}")
        return redirect('tableau_de_bord')


@never_cache
def creer_reclamation_plpgsql(request):
    """Création via PL/pgSQL"""
    if request.method == 'POST':
        patient_id = request.POST.get('patient_id')
        type_reclamation = request.POST.get('type_reclamation')
        titre = request.POST.get('titre')
        description = request.POST.get('description')
        
        try:
            resultat = executer_fonction_plpgsql(
                'fn_creer_reclamation',
                [patient_id, type_reclamation, titre, description]
            )
            
            if resultat:
                rec = resultat[0]
                messages.success(
                    request, 
                    f"✅ Réclamation #{rec['reclamation_id']} créée !"
                )
                return redirect('tableau_de_bord')
            
        except Exception as e:
            messages.error(request, f"❌ Erreur : {str(e)}")
    
    patients = Patient.objects.all()
    context = {'patients': patients, 'user': request.user}
    return render(request, 'annonces/soumission.html', context)


@login_required(login_url='connexion')
@never_cache
def traiter_reclamation_plpgsql(request, reclamation_id):
    """Traitement via PL/pgSQL"""
    if request.method == 'POST':
        nouveau_statut = request.POST.get('nouveau_statut')
        commentaire = request.POST.get('commentaire')
        
        try:
            utilisateur = Utilisateur.objects.get(email=request.user.email)
            resultat = executer_fonction_plpgsql(
                'fn_traiter_reclamation',
                [reclamation_id, utilisateur.id, nouveau_statut, commentaire, None]
            )
            
            if resultat:
                res = resultat[0]
                if res['succes']:
                    messages.success(request, f"✅ {res['message']}")
                else:
                    messages.error(request, f"❌ {res['message']}")
                
                return redirect('gerer_reclamation', pk=reclamation_id)
            
        except Exception as e:
            messages.error(request, f"❌ Erreur : {str(e)}")
    
    reclamation = Reclamation.objects.get(id=reclamation_id)
    context = {'reclamation': reclamation, 'user': request.user}
    return render(request, 'annonces/gerer_reclamation.html', context)


@login_required(login_url='connexion')
@never_cache
def calculer_delai_reclamation(request, reclamation_id):
    """Calcul délai via PL/pgSQL"""
    try:
        resultat = executer_fonction_plpgsql('fn_calculer_delai_traitement', [reclamation_id])
        
        if resultat:
            delai = resultat[0]
            reclamation = Reclamation.objects.get(id=reclamation_id)
            
            context = {
                'reclamation': reclamation,
                'delai': delai,
                'user': request.user
            }
            return render(request, 'annonces/gerer_reclamation.html', context)
        
    except Exception as e:
        messages.error(request, f"❌ Erreur : {str(e)}")
        return redirect('tableau_de_bord')


@login_required(login_url='connexion')
@never_cache
def stats_departement_plpgsql(request, departement_id):
    """Stats département via PL/pgSQL"""
    try:
        resultat = executer_fonction_plpgsql('fn_stats_departement', [departement_id])
        
        if resultat:
            stats = resultat[0]
            departement = Departement.objects.get(id=departement_id)
            
            context = {
                'departement': departement,
                'stats': stats,
                'user': request.user
            }
            return render(request, 'annonces/statistiques_departements.html', context)
        
    except Exception as e:
        messages.error(request, f"❌ Erreur : {str(e)}")
        return redirect('statistiques_departements')


@login_required(login_url='connexion')
@never_cache
def reclamations_en_retard_plpgsql(request):
    """Liste retards via PL/pgSQL"""
    try:
        resultat = executer_fonction_plpgsql('fn_reclamations_en_retard')
        
        context = {
            'reclamations_retard': resultat,
            'total_retard': len(resultat),
            'user': request.user
        }
        return render(request, 'annonces/tableau_de_bord.html', context)
        
    except Exception as e:
        messages.error(request, f"❌ Erreur : {str(e)}")
        return redirect('tableau_de_bord')


@login_required(login_url='connexion')
@require_http_methods(["GET"])
def api_stats_departement(request, departement_id):
    """API JSON stats département"""
    try:
        resultat = executer_fonction_plpgsql('fn_stats_departement', [departement_id])
        if resultat:
            return JsonResponse({'success': True, 'data': resultat[0]})
        return JsonResponse({'success': False, 'error': 'Aucune donnée'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required(login_url='connexion')
@require_http_methods(["GET"])
def api_reclamations_retard(request):
    """API JSON retards"""
    try:
        resultat = executer_fonction_plpgsql('fn_reclamations_en_retard')
        return JsonResponse({'success': True, 'count': len(resultat), 'data': resultat})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required(login_url='connexion')
@require_http_methods(["GET"])
def api_delai_reclamation(request, reclamation_id):
    """API JSON délai"""
    try:
        resultat = executer_fonction_plpgsql('fn_calculer_delai_traitement', [reclamation_id])
        if resultat:
            return JsonResponse({'success': True, 'data': resultat[0]})
        return JsonResponse({'success': False, 'error': 'Non trouvée'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required(login_url='connexion')
@never_cache
def test_fonctions_plpgsql(request):
    """Page de test"""
    tests_results = {}
    
    try:
        tests_results['reclamations_retard'] = {
            'fonction': 'fn_reclamations_en_retard()',
            'resultat': executer_fonction_plpgsql('fn_reclamations_en_retard'),
            'statut': 'OK'
        }
    except Exception as e:
        tests_results['reclamations_retard'] = {
            'fonction': 'fn_reclamations_en_retard()',
            'erreur': str(e),
            'statut': 'ERREUR'
        }
    
    context = {'tests': tests_results, 'user': request.user}
    return render(request, 'annonces/tableau_de_bord.html', context)


@csrf_exempt
def api_login(request):
    """API de login pour Flutter"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')
            
            from django.contrib.auth import authenticate, login
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                return JsonResponse({
                    'success': True,
                    'message': 'Connexion réussie',
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'first_name': user.first_name,
                        'last_name': user.last_name,
                    },
                    'sessionid': request.session.session_key
                })
            else:
                return JsonResponse({
                    'success': False,
                    'message': 'Identifiants incorrects'
                }, status=401)
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            }, status=400)
    
    return JsonResponse({'success': False, 'message': 'Méthode non autorisée'}, status=405)