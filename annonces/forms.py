from django import forms
from django.core.exceptions import ValidationError
from .models import (
    Patient, 
    Reclamation, 
    Departement, 
    HistoriqueTraitement, 
    Utilisateur, 
    TYPE_RECLAMATION_CHOICES
)

# ===============================================
# Formulaire Combiné (Form) - Soumission Publique
# ===============================================

class SoumissionReclamationForm(forms.Form):
    """
    Formulaire unique combinant les champs Patient et Reclamation
    pour une soumission facile, avec validation personnalisée.
    """
    
    # -----------------------------------------------
    # 1. Champs du Patient (Identification)
    # -----------------------------------------------
    
    # Rendu obligatoire car fait partie de la contrainte unique_together
    nom = forms.CharField(
        max_length=100, 
        widget=forms.TextInput(attrs={'placeholder': 'Votre nom de famille'}),
        label="Nom"
    )
    
    prenom = forms.CharField(
        max_length=100, 
        widget=forms.TextInput(attrs={'placeholder': 'Votre prénom'}),
        label="Prénom"
    )
    
    email = forms.EmailField(
        help_text="Utilisé pour le suivi de votre dossier.",
        widget=forms.EmailInput(attrs={'placeholder': 'exemple@email.com'}),
        label="E-mail"
    )
    
    # Rendu obligatoire car il est la clé d'identification principale avec nom/prénom
    telephone = forms.CharField(
        max_length=20, 
        # required=True (déjà implicite par CharField sans required=False)
        widget=forms.TextInput(attrs={'placeholder': 'Ex: 01 23 45 67 89'}),
        label="Téléphone"
    )
    
    date_naissance = forms.DateField(
        required=False, 
        widget=forms.DateInput(attrs={'type': 'date'}),
        label="Date de naissance (facultatif)"
    )
    
    # -----------------------------------------------
    # 2. Champs de la Réclamation
    # -----------------------------------------------
    
    departement_cible = forms.ModelChoiceField(
        queryset=Departement.objects.all(), 
        required=True,
        label="Département/Service concerné",
        empty_label="Sélectionnez un service..."
    )
    
    type_reclamation = forms.ChoiceField(
        choices=TYPE_RECLAMATION_CHOICES,
        label="Nature de la réclamation"
    )
    
    titre = forms.CharField(
        max_length=255, 
        label="Sujet de la réclamation",
        widget=forms.TextInput(attrs={'placeholder': 'Ex: Problème de facturation suite à une opération'})
    )
    
    description = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 6, 'placeholder': 'Décrivez en détail les faits et les dates (minimum 50 caractères).'}), 
        label="Description complète"
    )

    # -----------------------------------------------
    # 3. Validation Personnalisée
    # -----------------------------------------------
    def clean_telephone(self):
        """Nettoyage du téléphone pour s'assurer qu'il est bien fourni."""
        telephone = self.cleaned_data.get('telephone')
        if not telephone:
             # Cette vérification est redondante si required=True, mais c'est une bonne pratique.
            raise ValidationError("Le numéro de téléphone est obligatoire pour l'identification du patient.")
        
        # Vous pourriez ajouter ici une vérification de format (ex: regex)
        
        return telephone

    def clean(self):
        """
        Validation globale du formulaire.
        Si vous voulez une validation stricte (Nom+Prénom+Téléphone DOIT correspondre 
        à un patient existant pour pouvoir soumettre), c'est ici qu'il faut la faire.
        """
        cleaned_data = super().clean()
        
        # Exemple de validation pour garantir que le téléphone est fourni
        if not cleaned_data.get('telephone'):
            # L'erreur sera levée par clean_telephone, mais c'est pour l'exemple.
            pass 
        
        # Optionnel: Validation Stricte
        # Si vous voulez forcer le patient à exister AVANT la soumission:
        # try:
        #     Patient.objects.get(
        #         nom=cleaned_data.get('nom'),
        #         prenom=cleaned_data.get('prenom'),
        #         telephone=cleaned_data.get('telephone')
        #     )
        # except Patient.DoesNotExist:
        #     raise ValidationError(
        #         "Vos coordonnées ne correspondent pas à un patient enregistré. Veuillez contacter le secrétariat."
        #     )

        # Nous laissons la vue (views.py) gérer le get_or_create, ce qui est plus flexible.
        return cleaned_data


# ===============================================
# Formulaires Basés sur Modèle (ModelForm) - Utilitaires
# ===============================================

# Ces formulaires ne sont pas utilisés directement, mais gardés pour référence.
class PatientForm(forms.ModelForm):
    """Formulaire pour collecter les informations du patient."""
    class Meta:
        model = Patient
        fields = ['nom', 'prenom', 'email', 'telephone', 'date_naissance']
        widgets = {
            'date_naissance': forms.DateInput(attrs={'type': 'date'}),
        }

class ReclamationForm(forms.ModelForm):
    """Formulaire pour collecter les détails de la réclamation (sans les champs internes)."""
    class Meta:
        model = Reclamation
        fields = ['departement_cible', 'type_reclamation', 'titre', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5}),
        }

# ===============================================
# FORMULAIRES DE GESTION (Côté Agent)
# ===============================================

class ReclamationGestionForm(forms.ModelForm):
    """
    Formulaire utilisé par l'Agent Qualité pour modifier le statut, 
    la priorité, et l'agent affecté d'une réclamation.
    """
    # Filtrez les utilisateurs pour afficher seulement ceux ayant un rôle d'agent qualité ou similaire, si désiré
    agent_affecte = forms.ModelChoiceField(
        queryset=Utilisateur.objects.all(), 
        label="Agent Affecté",
        required=False,
        empty_label="Non assigné"
    )

    class Meta:
        model = Reclamation
        # Champs que l'agent peut modifier
        fields = ['statut', 'priorite', 'agent_affecte']
        widgets = {
            'statut': forms.Select(attrs={'class': 'form-select'}),
            'priorite': forms.Select(attrs={'class': 'form-select'}),
        }


class HistoriqueTraitementForm(forms.ModelForm):
    """
    Formulaire utilisé par l'Agent Qualité pour ajouter une entrée
    dans l'historique de traitement (commentaire).
    """
    class Meta:
        model = HistoriqueTraitement
        # Nous n'incluons pas utilisateur, reclamation, ou nouveau_statut, car la vue s'en occupe
        fields = ['commentaire'] 
        widgets = {
            'commentaire': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Ajouter une note ou une action effectuée...'}),
        }


        # ===============================================
# Formulaire pour l'étape 2 uniquement (Réclamation)
# ===============================================

# ===============================================
# Formulaire pour l'étape 2 uniquement (Réclamation)
# ===============================================

class ReclamationSeuleForm(forms.ModelForm):
    """
    Formulaire pour soumettre uniquement la réclamation
    (utilisé après vérification du patient)
    Le département est récupéré automatiquement depuis le dossier patient
    """
    class Meta:
        model = Reclamation
        # ✅ RETIRÉ 'departement_cible' - il sera assigné automatiquement
        fields = ['type_reclamation', 'titre', 'description']
        
        widgets = {
            'type_reclamation': forms.Select(attrs={
                'style': 'width:100%; padding:14px 16px; border:2px solid #e2e8f0; border-radius:12px; font-size:15px; transition: all 0.3s;',
            }),
            'titre': forms.TextInput(attrs={
                'placeholder': 'Ex: Problème avec le service',
                'style': 'width:100%; padding:14px 16px; border:2px solid #e2e8f0; border-radius:12px; font-size:15px; transition: all 0.3s;',
            }),
            'description': forms.Textarea(attrs={
                'placeholder': 'Décrivez votre réclamation en détail (minimum 50 caractères)...',
                'rows': 6,
                'style': 'width:100%; padding:14px 16px; border:2px solid #e2e8f0; border-radius:12px; font-size:15px; transition: all 0.3s; resize: vertical;',
            }),
        }
        
        labels = {
            'type_reclamation': 'Type de Réclamation',
            'titre': 'Titre de la Réclamation',
            'description': 'Description Détaillée',
        }
    
    def clean_description(self):
        """Validation : la description doit avoir au moins 50 caractères"""
        description = self.cleaned_data.get('description', '')
        if len(description) < 50:
            raise ValidationError("La description doit contenir au moins 50 caractères.")
        return description