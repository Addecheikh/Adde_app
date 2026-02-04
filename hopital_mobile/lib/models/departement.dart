class Departement {
  final int id;
  final String nom;
  final String? description;
  final DateTime? createdAt;
  Departement({required this.id, required this.nom, this.description, this.createdAt});
  factory Departement.fromJson(Map<String, dynamic> json) => Departement(id: json["id"], nom: json["nom"], description: json["description"], createdAt: json["created_at"] != null ? DateTime.parse(json["created_at"]) : null);
  Map<String, dynamic> toJson() => {"id": id, "nom": nom, "description": description};
}
