import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import pickle
import os
from django.conf import settings

class ReclamationClassifier:
    """
    Modèle de classification des réclamations
    Prédit : Type de réclamation et Priorité
    """
    
    def __init__(self):
        self.vectorizer = TfidfVectorizer(max_features=500, ngram_range=(1, 2))
        self.type_classifier = RandomForestClassifier(n_estimators=100, random_state=42)
        self.priorite_classifier = RandomForestClassifier(n_estimators=100, random_state=42)
        self.is_trained = False
        
    def prepare_data(self, reclamations):
        """Préparer les données pour l'entraînement"""
        data = []
        
        for reclamation in reclamations:
            # Combiner titre et description pour plus de contexte
            text = f"{reclamation.titre} {reclamation.description}"
            
            data.append({
                'text': text,
                'type': reclamation.type_reclamation,
                'priorite': reclamation.priorite,
                # ✅ CORRECTION ICI : .nom → .nom_departement
                'departement': reclamation.departement_cible.nom_departement if reclamation.departement_cible else 'Inconnu'
            })
        
        return pd.DataFrame(data)
    
    def train(self, reclamations):
        """Entraîner le modèle"""
        if len(reclamations) < 20:
            print("⚠️ Pas assez de données pour entraîner le modèle (minimum 20 réclamations)")
            return False
        
        df = self.prepare_data(reclamations)
        
        # Vectorisation du texte
        X = self.vectorizer.fit_transform(df['text'])
        
        # Labels
        y_type = df['type']
        y_priorite = df['priorite']
        
        # Split train/test
        X_train, X_test, y_type_train, y_type_test = train_test_split(
            X, y_type, test_size=0.2, random_state=42
        )
        
        _, _, y_priorite_train, y_priorite_test = train_test_split(
            X, y_priorite, test_size=0.2, random_state=42
        )
        
        # Entraînement
        print("🔄 Entraînement du modèle de classification du type...")
        self.type_classifier.fit(X_train, y_type_train)
        
        print("🔄 Entraînement du modèle de classification de la priorité...")
        self.priorite_classifier.fit(X_train, y_priorite_train)
        
        # Évaluation
        type_pred = self.type_classifier.predict(X_test)
        priorite_pred = self.priorite_classifier.predict(X_test)
        
        type_accuracy = accuracy_score(y_type_test, type_pred)
        priorite_accuracy = accuracy_score(y_priorite_test, priorite_pred)
        
        print(f"✅ Précision Type: {type_accuracy:.2%}")
        print(f"✅ Précision Priorité: {priorite_accuracy:.2%}")
        
        self.is_trained = True
        return True
    
    def predict(self, titre, description):
        """Prédire le type et la priorité d'une nouvelle réclamation"""
        if not self.is_trained:
            return None, None, 0.0, 0.0
        
        text = f"{titre} {description}"
        X = self.vectorizer.transform([text])
        
        # Prédictions
        type_pred = self.type_classifier.predict(X)[0]
        priorite_pred = self.priorite_classifier.predict(X)[0]
        
        # Probabilités (confiance)
        type_proba = self.type_classifier.predict_proba(X)[0].max()
        priorite_proba = self.priorite_classifier.predict_proba(X)[0].max()
        
        return type_pred, priorite_pred, type_proba, priorite_proba
    
    def save_model(self, path='ml_models/'):
        """Sauvegarder le modèle"""
        os.makedirs(path, exist_ok=True)
        
        with open(f"{path}vectorizer.pkl", 'wb') as f:
            pickle.dump(self.vectorizer, f)
        
        with open(f"{path}type_classifier.pkl", 'wb') as f:
            pickle.dump(self.type_classifier, f)
        
        with open(f"{path}priorite_classifier.pkl", 'wb') as f:
            pickle.dump(self.priorite_classifier, f)
        
        print(f"✅ Modèle sauvegardé dans {path}")
    
    def load_model(self, path='ml_models/'):
        """Charger le modèle"""
        try:
            with open(f"{path}vectorizer.pkl", 'rb') as f:
                self.vectorizer = pickle.load(f)
            
            with open(f"{path}type_classifier.pkl", 'rb') as f:
                self.type_classifier = pickle.load(f)
            
            with open(f"{path}priorite_classifier.pkl", 'rb') as f:
                self.priorite_classifier = pickle.load(f)
            
            self.is_trained = True
            print("✅ Modèle chargé avec succès")
            return True
        except FileNotFoundError:
            print("❌ Aucun modèle sauvegardé trouvé")
            return False


# Instance globale du modèle
classifier = ReclamationClassifier()