# serializers.py - Dans ton app Django

from rest_framework import serializers
from .models import (
    Patient, 
    Reclamation, 
    HistoriqueTraitement, 
    Utilisateur,
    Departement
)
from django.contrib.auth.models import User


# ============================================
# SERIALIZER PATIENT
# ============================================

class PatientSerializer(serializers.ModelSerializer):
    """Serializer pour les patients"""
    
    class Meta:
        model = Patient
        fields = [
            'id', 
            'nom', 
            'prenom', 
            'email', 
            'telephone', 
            'date_naissance', 
            'date_inscription'
        ]
        read_only_fields = ['id', 'date_inscription']
    
    def get_full_name(self, obj):
        return f"{obj.prenom} {obj.nom}"


# ============================================
# SERIALIZER DÉPARTEMENT (CORRIGÉ)
# ============================================

class DepartementSerializer(serializers.ModelSerializer):
    """Serializer pour les départements"""
    responsable = serializers.SerializerMethodField()
    email = serializers.SerializerMethodField()
    
    class Meta:
        model = Departement
        fields = ['id', 'nom_departement', 'responsable', 'email']
    
    def get_responsable(self, obj):
        if obj.chef_departement:
            return f"{obj.chef_departement.prenom} {obj.chef_departement.nom}"
        return None
    
    def get_email(self, obj):
        if obj.chef_departement:
            return obj.chef_departement.email
        return None




# ============================================
# SERIALIZER UTILISATEUR
# ============================================

class UtilisateurSerializer(serializers.ModelSerializer):
    """Serializer pour les agents/utilisateurs"""
    nom_complet = serializers.SerializerMethodField()
    
    class Meta:
        model = Utilisateur
        fields = [
            'id',
            'nom',
            'prenom', 
            'nom_complet',
            'email',
            'role',
            'departement'
        ]
    
    def get_nom_complet(self, obj):
        return f"{obj.prenom} {obj.nom}"


# ============================================
# SERIALIZER HISTORIQUE TRAITEMENT
# ============================================

class HistoriqueTraitementSerializer(serializers.ModelSerializer):
    """Serializer pour l'historique des traitements"""
    utilisateur_nom = serializers.SerializerMethodField()
    
    class Meta:
        model = HistoriqueTraitement
        fields = [
            'id',
            'reclamation',
            'utilisateur',
            'utilisateur_nom',
            'commentaire',
            'nouveau_statut',
            'date_modification'
        ]
        read_only_fields = ['id', 'date_modification']
    
    def get_utilisateur_nom(self, obj):
        if obj.utilisateur:
            return f"{obj.utilisateur.prenom} {obj.utilisateur.nom}"
        return "Système"


# ============================================
# SERIALIZER RÉCLAMATION (Liste)
# ============================================

class ReclamationListSerializer(serializers.ModelSerializer):
    """Serializer pour la liste des réclamations (léger)"""
    patient_nom = serializers.SerializerMethodField()
    departement_nom = serializers.CharField(
        source='departement_cible.nom_departement', 
        read_only=True
    )
    statut_display = serializers.CharField(
        source='get_statut_display', 
        read_only=True
    )
    priorite_display = serializers.CharField(
        source='get_priorite_display', 
        read_only=True
    )
    
    class Meta:
        model = Reclamation
        fields = [
            'id',
            'titre',
            'patient_nom',
            'departement_nom',
            'statut',
            'statut_display',
            'priorite',
            'priorite_display',
            'type_reclamation',
            'date_soumission',
            'date_resolution'
        ]
    
    def get_patient_nom(self, obj):
        return f"{obj.patient.prenom} {obj.patient.nom}"


# ============================================
# SERIALIZER RÉCLAMATION (Détail)
# ============================================

class ReclamationDetailSerializer(serializers.ModelSerializer):
    """Serializer détaillé pour une réclamation"""
    patient = PatientSerializer(read_only=True)
    departement_cible = DepartementSerializer(read_only=True)
    agent_affecte = UtilisateurSerializer(read_only=True)
    historique = HistoriqueTraitementSerializer(
        source='historiques', 
        many=True, 
        read_only=True
    )
    statut_display = serializers.CharField(
        source='get_statut_display', 
        read_only=True
    )
    priorite_display = serializers.CharField(
        source='get_priorite_display', 
        read_only=True
    )
    
    class Meta:
        model = Reclamation
        fields = [
            'id',
            'patient',
            'titre',
            'description',
            'type_reclamation',
            'departement_cible',
            'priorite',
            'priorite_display',
            'statut',
            'statut_display',
            'agent_affecte',
            'date_soumission',
            'date_resolution',
            'historique'
        ]
        read_only_fields = ['id', 'date_soumission']


# ============================================
# SERIALIZER CRÉATION RÉCLAMATION (Public)
# ============================================

class ReclamationCreateSerializer(serializers.ModelSerializer):
    """Serializer pour créer une réclamation (sans authentification)"""
    patient_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = Reclamation
        fields = [
            'patient_id',
            'titre',
            'description',
            'type_reclamation',
            'departement_cible'
        ]
    
    def create(self, validated_data):
        patient_id = validated_data.pop('patient_id')
        patient = Patient.objects.get(id=patient_id)
        
        reclamation = Reclamation.objects.create(
            patient=patient,
            statut='OUVERTE',
            priorite='NORMALE',
            **validated_data
        )
        
        return reclamation


# ============================================
# SERIALIZER MISE À JOUR RÉCLAMATION (Personnel)
# ============================================

class ReclamationUpdateSerializer(serializers.ModelSerializer):
    """Serializer pour mettre à jour une réclamation (personnel uniquement)"""
    
    class Meta:
        model = Reclamation
        fields = [
            'statut',
            'priorite',
            'agent_affecte',
            'departement_cible'
        ]


# ============================================
# SERIALIZER AUTHENTIFICATION
# ============================================

class LoginSerializer(serializers.Serializer):
    """Serializer pour la connexion"""
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)


class UserSerializer(serializers.ModelSerializer):
    """Serializer pour l'utilisateur Django"""
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']
        read_only_fields = ['id']


# ============================================
# SERIALIZER VÉRIFICATION PATIENT
# ============================================

class PatientVerificationSerializer(serializers.Serializer):
    """Serializer pour vérifier l'identité d'un patient"""
    nom = serializers.CharField(required=True)
    prenom = serializers.CharField(required=True, allow_blank=True)
    telephone = serializers.CharField(required=True)