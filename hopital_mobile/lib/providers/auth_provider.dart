import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';

class AuthProvider extends ChangeNotifier {
  bool _isAuthenticated = false;
  String? _userRole;
  String? _userName;
  String? _userId;
  String? _sessionId;
  bool _isLoading = false;
  String? _errorMessage;

  bool get isAuthenticated => _isAuthenticated;
  String? get userRole => _userRole;
  String? get userName => _userName;
  String? get userId => _userId;
  String? get sessionId => _sessionId;
  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;

  static const String baseUrl = 'http://127.0.0.1:8000/reclamations';  // ← CHANGÉ

  // Client HTTP partagé pour toutes les requêtes
  static final http.Client _client = http.Client();

  Future<bool> loginStaff(String username, String password) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      if (username.isEmpty || password.isEmpty) {
        _errorMessage = 'Username et mot de passe requis';
        _isLoading = false;
        notifyListeners();
        return false;
      }

      final response = await _client.post(
        Uri.parse('$baseUrl/api/auth/login/'),  // ← Utilise baseUrl
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
        body: jsonEncode({
          'username': username,
          'password': password,
        }),
      );

      if (kDebugMode) {
        print('🔐 Login Status: ${response.statusCode}');
        print('🔐 Login Response: ${response.body}');
        print('🔐 Response Headers: ${response.headers}');
      }

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        
        if (data['success'] == true) {
          _isAuthenticated = true;
          _sessionId = data['sessionid'];
          
          final user = data['user'];
          _userId = user['id']?.toString();
          _userName = user['username'];
          _userRole = 'personnel';
          
          if (kDebugMode) {
            print('✅ Login réussi');
            print('   Username: $_userName');
            print('   Session ID: $_sessionId');
          }
          
          _isLoading = false;
          notifyListeners();
          return true;
        } else {
          _errorMessage = data['message'] ?? 'Connexion échouée';
          _isLoading = false;
          notifyListeners();
          return false;
        }
      } else if (response.statusCode == 401) {
        final data = jsonDecode(response.body);
        _errorMessage = data['message'] ?? 'Identifiants incorrects';
        _isLoading = false;
        notifyListeners();
        return false;
      } else {
        _errorMessage = 'Erreur de connexion (${response.statusCode})';
        _isLoading = false;
        notifyListeners();
        return false;
      }
    } catch (e) {
      _errorMessage = 'Erreur: $e';
      if (kDebugMode) {
        print('❌ Erreur login: $e');
      }
      _isLoading = false;
      notifyListeners();
      return false;
    }
  }

  void login(String role, {String? name}) {
    _isAuthenticated = true;
    _userRole = role;
    _userName = name;
    notifyListeners();
  }

  Future<void> logout() async {
    try {
      if (_sessionId != null) {
        await _client.post(
          Uri.parse('$baseUrl/api/auth/logout/'),  // ← Utilise baseUrl
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Cookie': 'sessionid=$_sessionId',
          },
        );
      }
    } catch (e) {
      if (kDebugMode) {
        print('Erreur logout: $e');
      }
    } finally {
      _isAuthenticated = false;
      _userRole = null;
      _userName = null;
      _userId = null;
      _sessionId = null;
      _errorMessage = null;
      notifyListeners();
    }
  }

  // Retourne le client HTTP partagé
  static http.Client getClient() {
    return _client;
  }

  Map<String, String> getAuthHeaders() {
    if (kDebugMode) {
      print('📤 getAuthHeaders appelé');
      print('   Session ID: $_sessionId');
    }
    
    return {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      'Cookie': 'sessionid=$_sessionId',
    };
  }
}