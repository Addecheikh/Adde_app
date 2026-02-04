import "dart:convert";
import "package:http/http.dart" as http;
import "package:shared_preferences/shared_preferences.dart";
import "../config/api_config.dart";
import "../models/utilisateur.dart";
class AuthService {
  static const String _tokenKey = "auth_token";
  static const String _userKey = "user_data";
  Future<Map<String, dynamic>?> login(String email, String password) async {
    try {
      final response = await http.post(Uri.parse("${ApiConfig.baseUrl}${ApiConfig.login}"), headers: {"Content-Type": "application/json", "Accept": "application/json"}, body: jsonEncode({"email": email, "password": password})).timeout(ApiConfig.connectionTimeout);
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        await _saveCredentials(data["token"], data["user"]);
        return data;
      }
      return null;
    } catch (e) {
      print("Login error: $e");
      return null;
    }
  }
  Future<void> _saveCredentials(String token, Map<String, dynamic> user) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_tokenKey, token);
    await prefs.setString(_userKey, jsonEncode(user));
  }
  Future<String?> getToken() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_tokenKey);
  }
  Future<Utilisateur?> getCurrentUser() async {
    final prefs = await SharedPreferences.getInstance();
    final userJson = prefs.getString(_userKey);
    if (userJson != null) {
      return Utilisateur.fromJson(jsonDecode(userJson));
    }
    return null;
  }
  Future<bool> isLoggedIn() async {
    final token = await getToken();
    return token != null;
  }
  Future<void> logout() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_tokenKey);
    await prefs.remove(_userKey);
  }
}
