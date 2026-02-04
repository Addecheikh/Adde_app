class Patient {
  final int id;
  final String nom;
  final String prenom;
  final String numeroDossier;
  final String? dateNaissance;
  final String? telephone;
  final String? email;
  Patient({required this.id, required this.nom, required this.prenom, required this.numeroDossier, this.dateNaissance, this.telephone, this.email});
  factory Patient.fromJson(Map<String, dynamic> json) => Patient(id: json["id"], nom: json["nom"], prenom: json["prenom"], numeroDossier: json["numero_dossier"], dateNaissance: json["date_naissance"], telephone: json["telephone"], email: json["email"]);
  Map<String, dynamic> toJson() => {"id": id, "nom": nom, "prenom": prenom, "numero_dossier": numeroDossier, "date_naissance": dateNaissance, "telephone": telephone, "email": email};
  String get nomComplet => "$prenom $nom";
}
