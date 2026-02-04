class ApiConfig {
  static const String baseUrl = "http://localhost:8000/api";
  static const String login = "/login";
  static const String logout = "/logout";
  static const String verifyPatient = "/patients/verify";
  static const String reclamations = "/reclamations";
  static const String departements = "/departements";
  static const String users = "/users";
  static const Duration connectionTimeout = Duration(seconds: 30);
  static const Duration receiveTimeout = Duration(seconds: 30);
}
