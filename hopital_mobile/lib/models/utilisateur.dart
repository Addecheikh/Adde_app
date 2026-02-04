class Utilisateur {
  final int id;
  final String nom;
  final String prenom;
  final String email;
  final String role;
  final int? departementId;
  final DateTime? createdAt;
  Utilisateur({required this.id, required this.nom, required this.prenom, required this.email, required this.role, this.departementId, this.createdAt});
  factory Utilisateur.fromJson(Map<String, dynamic> json) => Utilisateur(id: json["id"], nom: json["nom"], prenom: json["prenom"], email: json["email"], role: json["role"], departementId: json["departement_id"], createdAt: json["created_at"] != null ? DateTime.parse(json["created_at"]) : null);
  Map<String, dynamic> toJson() => {"id": id, "nom": nom, "prenom": prenom, "email": email, "role": role, "departement_id": departementId};
  String get nomComplet => "$prenom $nom";
  bool get isAdmin => role == "admin";
  bool get isGestionnaire => role == "gestionnaire";
}
