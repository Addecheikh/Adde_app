import "patient.dart";
import "departement.dart";
class Reclamation {
  final int? id;
  final int patientId;
  final int? departementId;
  final String objet;
  final String description;
  final String statut;
  final String? reponse;
  final DateTime? dateReponse;
  final DateTime? createdAt;
  final DateTime? updatedAt;
  final Patient? patient;
  final Departement? departement;
  Reclamation({this.id, required this.patientId, this.departementId, required this.objet, required this.description, this.statut = "en_attente", this.reponse, this.dateReponse, this.createdAt, this.updatedAt, this.patient, this.departement});
  factory Reclamation.fromJson(Map<String, dynamic> json) => Reclamation(id: json["id"], patientId: json["patient_id"], departementId: json["departement_id"], objet: json["objet"], description: json["description"], statut: json["statut"] ?? "en_attente", reponse: json["reponse"], dateReponse: json["date_reponse"] != null ? DateTime.parse(json["date_reponse"]) : null, createdAt: json["created_at"] != null ? DateTime.parse(json["created_at"]) : null, updatedAt: json["updated_at"] != null ? DateTime.parse(json["updated_at"]) : null, patient: json["patient"] != null ? Patient.fromJson(json["patient"]) : null, departement: json["departement"] != null ? Departement.fromJson(json["departement"]) : null);
  Map<String, dynamic> toJson() => {"patient_id": patientId, "departement_id": departementId, "objet": objet, "description": description, "statut": statut, "reponse": reponse, "date_reponse": dateReponse?.toIso8601String()};
  String get statutLibelle { switch (statut) { case "en_attente": return "En attente"; case "en_cours": return "En cours de traitement"; case "resolu": return "Résolu"; case "rejete": return "Rejeté"; default: return statut; } }
}
