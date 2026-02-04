import 'package:flutter/foundation.dart';

class ReclamationProvider extends ChangeNotifier {
  List<Map<String, dynamic>> _reclamations = [];
  bool _isLoading = false;

  List<Map<String, dynamic>> get reclamations => _reclamations;
  bool get isLoading => _isLoading;

  // Charger les réclamations (simulation)
  Future<void> loadReclamations() async {
    _isLoading = true;
    notifyListeners();

    // Simuler un délai de chargement
    await Future.delayed(const Duration(seconds: 1));

    // Données de démonstration
    _reclamations = [
      {
        'id': '1',
        'titre': 'Problème de rendez-vous',
        'description': 'Mon rendez-vous a été annulé sans préavis',
        'statut': 'en_attente',
        'date': DateTime.now().subtract(const Duration(days: 2)),
        'patient': 'Jean Dupont',
      },
      {
        'id': '2',
        'titre': 'Équipement défectueux',
        'description': 'Le fauteuil roulant est cassé',
        'statut': 'en_cours',
        'date': DateTime.now().subtract(const Duration(days: 5)),
        'patient': 'Marie Martin',
      },
      {
        'id': '3',
        'titre': 'Qualité du repas',
        'description': 'Le repas était froid',
        'statut': 'resolue',
        'date': DateTime.now().subtract(const Duration(days: 10)),
        'patient': 'Pierre Bernard',
      },
    ];

    _isLoading = false;
    notifyListeners();
  }

  // Ajouter une réclamation
  void addReclamation(Map<String, dynamic> reclamation) {
    _reclamations.add(reclamation);
    notifyListeners();
  }

  // Supprimer une réclamation
  void removeReclamation(int index) {
    _reclamations.removeAt(index);
    notifyListeners();
  }

  // Mettre à jour une réclamation
  void updateReclamation(int index, Map<String, dynamic> reclamation) {
    _reclamations[index] = reclamation;
    notifyListeners();
  }

  // Filtrer par statut
  List<Map<String, dynamic>> getReclamationsByStatut(String statut) {
    if (statut == 'toutes') {
      return _reclamations;
    }
    return _reclamations
        .where((r) => r['statut'] == statut)
        .toList();
  }

  // Obtenir les statistiques
  Map<String, int> getStatistiques() {
    return {
      'total': _reclamations.length,
      'en_attente': _reclamations.where((r) => r['statut'] == 'en_attente').length,
      'en_cours': _reclamations.where((r) => r['statut'] == 'en_cours').length,
      'resolue': _reclamations.where((r) => r['statut'] == 'resolue').length,
    };
  }
}