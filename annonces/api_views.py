# api_views.py - API REST pour Flutter

from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth import authenticate, login, logout
from django.db.models import Q, Count
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

from .models import (
    Patient, 
    Reclamation, 
    HistoriqueTraitement, 
    Utilisateur,
    Departement
)
from .serializers import (
    PatientSerializer,
    ReclamationListSerializer,
    ReclamationDetailSerializer,
    ReclamationCreateSerializer,
    ReclamationUpdateSerializer,
    HistoriqueTraitementSerializer,
    DepartementSerializer,
    LoginSerializer,
    UserSerializer,
    PatientVerificationSerializer
)


# ============================================
# AUTHENTIFICATION
# ============================================

@api_view(['POST'])
@permission_classes([AllowAny])
def api_login(request):
    """
    Connexion pour le personnel
    POST: { "username": "...", "password": "..." }
    """
    serializer = LoginSerializer(data=request.data)
    
    if serializer.is_valid():
        username = serializer.validated_data['username']
        password = serializer.validated_data['password']
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            
            user_data = UserSerializer(user).data
            
            return Response({
                'success': True,
                'message': 'Connexion réussie',
                'user': user_data,
                'sessionid': request.session.session_key
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'success': False,
                'message': 'Identifiants incorrects'
            }, status=status.HTTP_401_UNAUTHORIZED)
    
    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_logout(request):
    """Déconnexion"""
    logout(request)
    return Response({
        'success': True,
        'message': 'Déconnexion réussie'
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_check_auth(request):
    """Vérifier si l'utilisateur est authentifié"""
    user_data = UserSerializer(request.user).data
    
    return Response({
        'success': True,
        'authenticated': True,
        'user': user_data
    }, status=status.HTTP_200_OK)


# ============================================
# VÉRIFICATION PATIENT (PUBLIC)
# ============================================

@api_view(['POST'])
@permission_classes([AllowAny])
def api_verify_patient(request):
    """
    Vérifier l'identité d'un patient
    POST: { "nom": "...", "prenom": "...", "telephone": "..." }
    """
    serializer = PatientVerificationSerializer(data=request.data)
    
    if serializer.is_valid():
        nom = serializer.validated_data['nom']
        prenom = serializer.validated_data.get('prenom', '')
        telephone = serializer.validated_data['telephone']
        
        try:
            # Recherche du patient
            if prenom:
                patient = Patient.objects.get(
                    nom__iexact=nom,
                    prenom__iexact=prenom,
                    telephone=telephone
                )
            else:
                patient = Patient.objects.get(
                    nom__iexact=nom,
                    telephone=telephone
                )
            
            patient_data = PatientSerializer(patient).data
            
            return Response({
                'success': True,
                'message': 'Patient trouvé',
                'patient': patient_data
            }, status=status.HTTP_200_OK)
            
        except Patient.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Aucun patient trouvé avec ces informations'
            }, status=status.HTTP_404_NOT_FOUND)
            
        except Patient.MultipleObjectsReturned:
            return Response({
                'success': False,
                'message': 'Plusieurs patients trouvés. Contactez l\'accueil'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================
# RÉCLAMATIONS (PUBLIC)
# ============================================

@api_view(['POST'])
@permission_classes([AllowAny])
def api_create_reclamation(request):
    """
    Créer une nouvelle réclamation (PUBLIC)
    POST: {
        "patient_id": 1,
        "titre": "...",
        "description": "...",
        "type_reclamation": "...",
        "departement_cible": 1
    }
    """
    serializer = ReclamationCreateSerializer(data=request.data)
    
    if serializer.is_valid():
        reclamation = serializer.save()
        
        detail_serializer = ReclamationDetailSerializer(reclamation)
        
        return Response({
            'success': True,
            'message': f'Réclamation #{reclamation.id} créée avec succès',
            'reclamation': detail_serializer.data
        }, status=status.HTTP_201_CREATED)
    
    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def api_patient_reclamations(request, patient_id):
    """
    Récupérer toutes les réclamations d'un patient
    GET: /api/patients/{patient_id}/reclamations/
    """
    try:
        patient = Patient.objects.get(id=patient_id)
    except Patient.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Patient non trouvé'
        }, status=status.HTTP_404_NOT_FOUND)
    
    reclamations = Reclamation.objects.filter(
        patient=patient
    ).select_related(
        'departement_cible', 
        'agent_affecte'
    ).order_by('-date_soumission')
    
    serializer = ReclamationListSerializer(reclamations, many=True)
    
    # Statistiques
    stats = {
        'total': reclamations.count(),
        'ouvertes': reclamations.filter(statut='OUVERTE').count(),
        'en_cours': reclamations.filter(statut='EN_COURS').count(),
        'resolues': reclamations.filter(statut__in=['CLOTUREE', 'REJETEE']).count()
    }
    
    return Response({
        'success': True,
        'reclamations': serializer.data,
        'stats': stats
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def api_reclamation_detail(request, reclamation_id):
    """
    Détail d'une réclamation avec historique
    GET: /api/reclamations/{id}/
    """
    try:
        reclamation = Reclamation.objects.select_related(
            'patient',
            'departement_cible',
            'agent_affecte'
        ).prefetch_related('historiques').get(id=reclamation_id)
    except Reclamation.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Réclamation non trouvée'
        }, status=status.HTTP_404_NOT_FOUND)
    
    serializer = ReclamationDetailSerializer(reclamation)
    
    return Response({
        'success': True,
        'reclamation': serializer.data
    }, status=status.HTTP_200_OK)


# ============================================
# RÉCLAMATIONS (PERSONNEL - SÉCURISÉ)
# ============================================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_all_reclamations(request):
    """
    Liste de toutes les réclamations (PERSONNEL uniquement)
    Supporte les filtres : ?statut=OUVERTE&priorite=URGENTE
    """
    reclamations = Reclamation.objects.all().select_related(
        'patient', 
        'departement_cible',
        'agent_affecte'
    ).order_by('-date_soumission')
    
    # Filtres
    statut = request.query_params.get('statut', None)
    priorite = request.query_params.get('priorite', None)
    search = request.query_params.get('search', None)
    
    if statut:
        reclamations = reclamations.filter(statut=statut)
    
    if priorite:
        reclamations = reclamations.filter(priorite=priorite)
    
    if search:
        reclamations = reclamations.filter(
            Q(titre__icontains=search) |
            Q(patient__nom__icontains=search) |
            Q(patient__prenom__icontains=search)
        )
    
    serializer = ReclamationListSerializer(reclamations, many=True)
    
    return Response({
        'success': True,
        'count': reclamations.count(),
        'reclamations': serializer.data
    }, status=status.HTTP_200_OK)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def api_update_reclamation(request, reclamation_id):
    """
    Mettre à jour une réclamation (PERSONNEL uniquement)
    PATCH: /api/reclamations/{id}/update/
    Body: { "statut": "EN_COURS", "priorite": "URGENTE" }
    """
    try:
        reclamation = Reclamation.objects.get(id=reclamation_id)
    except Reclamation.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Réclamation non trouvée'
        }, status=status.HTTP_404_NOT_FOUND)
    
    ancien_statut = reclamation.statut
    
    serializer = ReclamationUpdateSerializer(
        reclamation, 
        data=request.data, 
        partial=True
    )
    
    if serializer.is_valid():
        updated_reclamation = serializer.save()
        
        # Créer une entrée dans l'historique si le statut a changé
        if updated_reclamation.statut != ancien_statut:
            try:
                agent = Utilisateur.objects.get(email=request.user.email)
                
                HistoriqueTraitement.objects.create(
                    reclamation=updated_reclamation,
                    utilisateur=agent,
                    commentaire=f"Statut modifié : {updated_reclamation.get_statut_display()}",
                    nouveau_statut=updated_reclamation.statut
                )
            except Utilisateur.DoesNotExist:
                pass
        
        detail_serializer = ReclamationDetailSerializer(updated_reclamation)
        
        return Response({
            'success': True,
            'message': 'Réclamation mise à jour avec succès',
            'reclamation': detail_serializer.data
        }, status=status.HTTP_200_OK)
    
    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_add_comment(request, reclamation_id):
    """
    Ajouter un commentaire à une réclamation
    POST: /api/reclamations/{id}/comment/
    Body: { "commentaire": "..." }
    """
    try:
        reclamation = Reclamation.objects.get(id=reclamation_id)
    except Reclamation.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Réclamation non trouvée'
        }, status=status.HTTP_404_NOT_FOUND)
    
    commentaire = request.data.get('commentaire', '')
    
    if not commentaire:
        return Response({
            'success': False,
            'message': 'Le commentaire est requis'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        agent = Utilisateur.objects.get(email=request.user.email)
        
        historique = HistoriqueTraitement.objects.create(
            reclamation=reclamation,
            utilisateur=agent,
            commentaire=commentaire,
            nouveau_statut=reclamation.statut
        )
        
        serializer = HistoriqueTraitementSerializer(historique)
        
        return Response({
            'success': True,
            'message': 'Commentaire ajouté avec succès',
            'historique': serializer.data
        }, status=status.HTTP_201_CREATED)
        
    except Utilisateur.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Utilisateur non trouvé'
        }, status=status.HTTP_404_NOT_FOUND)


# ============================================
# STATISTIQUES (PERSONNEL)
# ============================================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_dashboard_stats(request):
    """
    Statistiques pour le dashboard
    GET: /api/stats/dashboard/
    """
    total = Reclamation.objects.count()
    ouvertes = Reclamation.objects.filter(statut='OUVERTE').count()
    en_cours = Reclamation.objects.filter(statut='EN_COURS').count()
    resolues = Reclamation.objects.filter(statut='CLOTUREE').count()
    rejetees = Reclamation.objects.filter(statut='REJETEE').count()
    
    taux_resolution = round((resolues / total * 100), 1) if total > 0 else 0
    
    # Réclamations par département
    by_dept = Reclamation.objects.values(
        'departement_cible__nom_departement'
    ).annotate(count=Count('id')).order_by('-count')[:5]
    
    # Réclamations récentes
    recentes = Reclamation.objects.select_related(
        'patient', 
        'departement_cible'
    ).order_by('-date_soumission')[:10]
    
    recentes_serializer = ReclamationListSerializer(recentes, many=True)
    
    stats = {
        'total': total,
        'ouvertes': ouvertes,
        'en_cours': en_cours,
        'resolues': resolues,
        'rejetees': rejetees,
        'taux_resolution': taux_resolution,
        'by_departement': list(by_dept),
        'recentes': recentes_serializer.data
    }
    
    return Response({
        'success': True,
        'stats': stats
    }, status=status.HTTP_200_OK)


# ============================================
# DÉPARTEMENTS
# ============================================

@api_view(['GET'])
@permission_classes([AllowAny])
def api_departements(request):
    """
    Liste de tous les départements
    GET: /api/departements/
    """
    departements = Departement.objects.all()
    serializer = DepartementSerializer(departements, many=True)
    
    return Response({
        'success': True,
        'count': departements.count(),
        'departements': serializer.data
    }, status=status.HTTP_200_OK)