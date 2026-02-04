// lib/services/api_service.dart
import 'dart:convert';
import 'package:http/http.dart' as http;
import '../config/api_config.dart';
import '../models/patient.dart';
import '../models/reclamation.dart';
import '../models/departement.dart';

class ApiService {
  String? _token;

  void setToken(String token) {
    _token = token;
  }

  Map<String, String> _getHeaders({bool includeAuth = false}) {
    final headers = {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    };
    
    if (includeAuth && _token != null) {
      headers['Authorization'] = 'Bearer $_token';
    }
    
    return headers;
  }

  // Vérification patient
  Future<Patient?> verifyPatient(String numeroDossier, String dateNaissance) async {
    try {
      final response = await http.post(
        Uri.parse('${ApiConfig.baseUrl}${ApiConfig.verifyPatient}'),
        headers: _getHeaders(),
        body: jsonEncode({
          'numero_dossier': numeroDossier,
          'date_naissance': dateNaissance,
        }),
      ).timeout(ApiConfig.connectionTimeout);

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        return Patient.fromJson(data['patient']);
      }
      return null;
    } catch (e) {
      print('Error verifying patient: $e');
      return null;
    }
  }

  // Réclamations
  Future<List<Reclamation>> getReclamations({int? patientId}) async {
    try {
      String url = '${ApiConfig.baseUrl}${ApiConfig.reclamations}';
      if (patientId != null) {
        url += '?patient_id=$patientId';
      }

      final response = await http.get(
        Uri.parse(url),
        headers: _getHeaders(includeAuth: true),
      ).timeout(ApiConfig.receiveTimeout);

      if (response.statusCode == 200) {
        final List data = jsonDecode(response.body);
        return data.map((json) => Reclamation.fromJson(json)).toList();
      }
      return [];
    } catch (e) {
      print('Error fetching reclamations: $e');
      return [];
    }
  }

  Future<Reclamation?> createReclamation(Reclamation reclamation) async {
    try {
      final response = await http.post(
        Uri.parse('${ApiConfig.baseUrl}${ApiConfig.reclamations}'),
        headers: _getHeaders(),
        body: jsonEncode(reclamation.toJson()),
      ).timeout(ApiConfig.connectionTimeout);

      if (response.statusCode == 201) {
        final data = jsonDecode(response.body);
        return Reclamation.fromJson(data);
      }
      return null;
    } catch (e) {
      print('Error creating reclamation: $e');
      return null;
    }
  }

  Future<Reclamation?> updateReclamation(int id, Map<String, dynamic> data) async {
    try {
      final response = await http.put(
        Uri.parse('${ApiConfig.baseUrl}${ApiConfig.reclamations}/$id'),
        headers: _getHeaders(includeAuth: true),
        body: jsonEncode(data),
      ).timeout(ApiConfig.connectionTimeout);

      if (response.statusCode == 200) {
        final responseData = jsonDecode(response.body);
        return Reclamation.fromJson(responseData);
      }
      return null;
    } catch (e) {
      print('Error updating reclamation: $e');
      return null;
    }
  }

  // Départements
  Future<List<Departement>> getDepartements() async {
    try {
      final response = await http.get(
        Uri.parse('${ApiConfig.baseUrl}${ApiConfig.departements}'),
        headers: _getHeaders(),
      ).timeout(ApiConfig.receiveTimeout);

      if (response.statusCode == 200) {
        final List data = jsonDecode(response.body);
        return data.map((json) => Departement.fromJson(json)).toList();
      }
      return [];
    } catch (e) {
      print('Error fetching departements: $e');
      return [];
    }
  }
}