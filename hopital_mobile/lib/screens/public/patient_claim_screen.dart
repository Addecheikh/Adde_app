import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';

class PatientClaimScreen extends StatefulWidget {
  const PatientClaimScreen({Key? key}) : super(key: key);

  @override
  State<PatientClaimScreen> createState() => _PatientClaimScreenState();
}

class _PatientClaimScreenState extends State<PatientClaimScreen> {
  // États
  bool _isVerifying = false;
  bool _isSubmitting = false;
  bool _patientVerified = false;
  bool _successSubmission = false;
  String? _errorMessage;
  
  // Données patient
  Map<String, dynamic>? _patient;
  List<dynamic> _departements = [];
  
  // Controllers - Vérification
  final _nomController = TextEditingController();
  final _prenomController = TextEditingController();
  final _telephoneController = TextEditingController();
  
  // Controllers - Réclamation
  final _titreController = TextEditingController();
  final _descriptionController = TextEditingController();
  
  // Sélections
  String? _selectedDepartement;
  String? _selectedType;
  
  final _formKeyVerif = GlobalKey<FormState>();
  final _formKeyReclamation = GlobalKey<FormState>();

  @override
  void initState() {
    super.initState();
    _loadDepartements();
  }

  @override
  void dispose() {
    _nomController.dispose();
    _prenomController.dispose();
    _telephoneController.dispose();
    _titreController.dispose();
    _descriptionController.dispose();
    super.dispose();
  }

  Future<void> _loadDepartements() async {
    print('=== Chargement départements ===');
    print('URL: http://127.0.0.1:8000/api/departements/');
    
    try {
      final response = await http.get(
        Uri.parse('http://127.0.0.1:8000/api/departements/'),
      );

      print('Status Code: ${response.statusCode}');
      print('Response: ${response.body}');

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        print('Données reçues: $data');
        
        if (data['success'] == true) {
          setState(() {
            _departements = data['departements'] ?? [];
          });
          print('Départements chargés: ${_departements.length}');
        } else {
          print('API a retourné success=false');
        }
      } else {
        print('Erreur HTTP: ${response.statusCode}');
      }
    } catch (e) {
      print('Erreur chargement départements: $e');
    }
  }

  Future<void> _verifyPatient() async {
    if (!_formKeyVerif.currentState!.validate()) return;

    setState(() {
      _isVerifying = true;
      _errorMessage = null;
    });

    print('=== Vérification patient ===');
    print('Nom: ${_nomController.text}');
    print('Prénom: ${_prenomController.text}');
    print('Téléphone: ${_telephoneController.text}');

    try {
      final response = await http.post(
        Uri.parse('http://127.0.0.1:8000/api/patients/verify/'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'nom': _nomController.text.trim(),
          'prenom': _prenomController.text.trim(),
          'telephone': _telephoneController.text.trim(),
        }),
      );

      print('Status Code: ${response.statusCode}');
      print('Response: ${response.body}');

      final data = jsonDecode(response.body);

      if (response.statusCode == 200 && data['success'] == true) {
        setState(() {
          _patientVerified = true;
          _patient = data['patient'];
          _isVerifying = false;
        });
        print('Patient vérifié: ${_patient}');
      } else {
        setState(() {
          _errorMessage = data['message'] ?? 'Patient non trouvé';
          _isVerifying = false;
        });
        print('Échec vérification: ${_errorMessage}');
      }
    } catch (e) {
      print('Erreur connexion: $e');
      setState(() {
        _errorMessage = 'Erreur de connexion au serveur: $e';
        _isVerifying = false;
      });
    }
  }

  Future<void> _submitReclamation() async {
    if (!_formKeyReclamation.currentState!.validate()) return;

    setState(() {
      _isSubmitting = true;
      _errorMessage = null;
    });

    print('=== Soumission réclamation ===');
    print('Patient ID: ${_patient!['id']}');
    print('Titre: ${_titreController.text}');
    print('Description: ${_descriptionController.text}');
    print('Type: $_selectedType');
    print('Département: $_selectedDepartement');

    try {
      final response = await http.post(
        Uri.parse('http://127.0.0.1:8000/api/reclamations/create/'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          // CORRECTION ICI : 'patient' au lieu de 'patient_id' selon ton serializer
          'patient': _patient!['id'],  // Change de 'patient_id' à 'patient'
          'titre': _titreController.text.trim(),
          'description': _descriptionController.text.trim(),
          'type_reclamation': _selectedType,
          // CORRECTION ICI : Le serializer attend l'ID, pas la conversion
          'departement_cible': _selectedDepartement,  // Envoie juste l'ID
        }),
      );

      print('Status Code: ${response.statusCode}');
      print('Response: ${response.body}');

      final data = jsonDecode(response.body);

      if (response.statusCode == 201 && data['success'] == true) {
        setState(() {
          _successSubmission = true;
          _isSubmitting = false;
        });
        print('Réclamation créée avec succès');
      } else {
        setState(() {
          _errorMessage = data['message'] ?? data['errors'] ?? 'Erreur lors de la soumission';
          _isSubmitting = false;
        });
        print('Échec soumission: ${_errorMessage}');
      }
    } catch (e) {
      print('Erreur connexion: $e');
      setState(() {
        _errorMessage = 'Erreur de connexion au serveur: $e';
        _isSubmitting = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_successSubmission) {
      return _buildSuccessScreen();
    }

    if (_patientVerified) {
      return _buildReclamationForm();
    }

    return _buildVerificationForm();
  }

  // ... Le reste du code reste identique (les widgets _build...)
  // Garde tous les widgets _buildVerificationForm, _buildReclamationForm, etc.
  // Ils n'ont pas besoin de modifications

  Widget _buildVerificationForm() {
    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: AppBar(
        title: const Text('Vérification d\'Identité'),
        backgroundColor: const Color(0xFF0ea5e9),
        elevation: 0,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Form(
          key: _formKeyVerif,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // Info Card
              Container(
                padding: const EdgeInsets.all(20),
                decoration: BoxDecoration(
                  color: const Color(0xFFf0f9ff),
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(color: const Color(0xFF0ea5e9).withOpacity(0.3)),
                ),
                child: Row(
                  children: [
                    Icon(Icons.info_outline, color: const Color(0xFF0c4a6e), size: 28),
                    const SizedBox(width: 16),
                    Expanded(
                      child: Text(
                        'Veuillez entrer les informations exactes que vous avez fournies lors de votre inscription à l\'hôpital.',
                        style: TextStyle(
                          color: const Color(0xFF0c4a6e),
                          fontSize: 14,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 32),

              // Error Message
              if (_errorMessage != null) ...[
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: const Color(0xFFfee2e2),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: const Color(0xFFef4444)),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.error_outline, color: Color(0xFF991b1b)),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          _errorMessage!,
                          style: const TextStyle(
                            color: Color(0xFF991b1b),
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 24),
              ],

              // Nom
              _buildTextField(
                controller: _nomController,
                label: 'Nom',
                icon: Icons.person_outline,
                hint: 'Votre nom de famille',
                validator: (v) => v!.isEmpty ? 'Nom requis' : null,
              ),
              const SizedBox(height: 20),

              // Prénom
              _buildTextField(
                controller: _prenomController,
                label: 'Prénom',
                icon: Icons.person_outline,
                hint: 'Votre prénom',
                validator: (v) => v!.isEmpty ? 'Prénom requis' : null,
              ),
              const SizedBox(height: 20),

              // Téléphone
              _buildTextField(
                controller: _telephoneController,
                label: 'Numéro de Téléphone',
                icon: Icons.phone_outlined,
                hint: 'Ex: +222 12 34 56 78',
                keyboardType: TextInputType.phone,
                validator: (v) => v!.isEmpty ? 'Téléphone requis' : null,
              ),
              const SizedBox(height: 32),

              // Submit Button
              SizedBox(
                height: 56,
                child: ElevatedButton(
                  onPressed: _isVerifying ? null : _verifyPatient,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF0ea5e9),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(16),
                    ),
                    elevation: 4,
                  ),
                  child: _isVerifying
                      ? const SizedBox(
                          height: 24,
                          width: 24,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                      : const Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            Icon(Icons.check_circle_outline, size: 22),
                            SizedBox(width: 12),
                            Text(
                              'Vérifier Mon Identité',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ],
                        ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildReclamationForm() {
    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: AppBar(
        title: const Text('Soumettre une Réclamation'),
        backgroundColor: const Color(0xFF0ea5e9),
        elevation: 0,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Form(
          key: _formKeyReclamation,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // Verified Badge
              Container(
                padding: const EdgeInsets.all(24),
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    colors: [Color(0xFFecfdf5), Color(0xFFd1fae5)],
                  ),
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(color: const Color(0xFF10b981), width: 2),
                ),
                child: Column(
                  children: [
                    Row(
                      children: [
                        Icon(Icons.check_circle, color: const Color(0xFF10b981), size: 32),
                        const SizedBox(width: 12),
                        const Text(
                          'Identité Vérifiée',
                          style: TextStyle(
                            color: Color(0xFF166534),
                            fontSize: 20,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 20),
                    Row(
                      children: [
                        Expanded(
                          child: _buildBadge(
                            'Nom Complet',
                            '${_patient!['prenom']} ${_patient!['nom']}',
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: _buildBadge(
                            'Téléphone',
                            _patient!['telephone'],
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 32),

              // Section Title
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: const Color(0xFFe0f2fe),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: const Icon(
                      Icons.description_outlined,
                      color: Color(0xFF8b5cf6),
                      size: 24,
                    ),
                  ),
                  const SizedBox(width: 12),
                  const Text(
                    'Détails de la Réclamation',
                    style: TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 24),

              // Error Message
              if (_errorMessage != null) ...[
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: const Color(0xFFfee2e2),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: const Color(0xFFef4444)),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.error_outline, color: Color(0xFF991b1b)),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          _errorMessage!,
                          style: const TextStyle(
                            color: Color(0xFF991b1b),
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 24),
              ],

              // Département
              _buildDropdown(
                label: 'Département Cible',
                icon: Icons.business_outlined,
                value: _selectedDepartement,
                items: _departements.map((dept) {
                  return DropdownMenuItem<String>(
                    value: dept['id'].toString(),
                    child: Text(dept['nom_departement']),
                  );
                }).toList(),
                onChanged: (v) => setState(() => _selectedDepartement = v),
                validator: (v) => v == null ? 'Département requis' : null,
              ),
              const SizedBox(height: 20),

              // Type
              _buildDropdown(
                label: 'Type de Réclamation',
                icon: Icons.label_outline,
                value: _selectedType,
                items: const [
                  DropdownMenuItem(value: 'SOINS', child: Text('Soins Médicaux')),
                  DropdownMenuItem(value: 'PERSONNEL', child: Text('Personnel')),
                  DropdownMenuItem(value: 'FACTURATION', child: Text('Facturation')),
                  DropdownMenuItem(value: 'INFRASTRUCTURE', child: Text('Infrastructure')),
                  DropdownMenuItem(value: 'AUTRE', child: Text('Autre')),
                ],
                onChanged: (v) => setState(() => _selectedType = v),
                validator: (v) => v == null ? 'Type requis' : null,
              ),
              const SizedBox(height: 20),

              // Titre
              _buildTextField(
                controller: _titreController,
                label: 'Titre de la Réclamation',
                icon: Icons.title_outlined,
                hint: 'Résumé en quelques mots',
                validator: (v) => v!.isEmpty ? 'Titre requis' : null,
              ),
              const SizedBox(height: 20),

              // Description
              _buildTextField(
                controller: _descriptionController,
                label: 'Description Détaillée',
                icon: Icons.description_outlined,
                hint: 'Décrivez votre réclamation en détail (min. 50 caractères)',
                maxLines: 6,
                validator: (v) {
                  if (v!.isEmpty) return 'Description requise';
                  if (v.length < 50) return 'Minimum 50 caractères';
                  return null;
                },
              ),
              const SizedBox(height: 32),

              // Submit Button
              SizedBox(
                height: 56,
                child: ElevatedButton(
                  onPressed: _isSubmitting ? null : _submitReclamation,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF0ea5e9),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(16),
                    ),
                    elevation: 4,
                  ),
                  child: _isSubmitting
                      ? const SizedBox(
                          height: 24,
                          width: 24,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                      : const Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            Icon(Icons.send, size: 22),
                            SizedBox(width: 12),
                            Text(
                              'Soumettre la Réclamation',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ],
                        ),
                ),
              ),

              const SizedBox(height: 20),

              // Privacy Notice
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(Icons.shield_outlined, size: 16, color: Colors.grey.shade600),
                  const SizedBox(width: 8),
                  Text(
                    'Vos données sont protégées et confidentielles',
                    style: TextStyle(fontSize: 12, color: Colors.grey.shade600),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildSuccessScreen() {
    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      body: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(32),
          child: Container(
            padding: const EdgeInsets.all(40),
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [Color(0xFFf0fdf4), Color(0xFFdcfce7)],
              ),
              borderRadius: BorderRadius.circular(24),
              border: Border.all(color: const Color(0xFF10b981), width: 2),
              boxShadow: [
                BoxShadow(
                  color: const Color(0xFF10b981).withOpacity(0.15),
                  blurRadius: 40,
                  offset: const Offset(0, 20),
                ),
              ],
            ),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TweenAnimationBuilder(
                  tween: Tween<double>(begin: 0, end: 1),
                  duration: const Duration(milliseconds: 600),
                  builder: (context, double value, child) {
                    return Transform.scale(
                      scale: value,
                      child: child,
                    );
                  },
                  child: const Icon(
                    Icons.check_circle,
                    size: 96,
                    color: Color(0xFF10b981),
                  ),
                ),
                const SizedBox(height: 32),
                const Text(
                  'Réclamation Soumise\navec Succès !',
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 28,
                    fontWeight: FontWeight.bold,
                    color: Color(0xFF166534),
                    height: 1.2,
                  ),
                ),
                const SizedBox(height: 16),
                const Text(
                  'Votre réclamation a été enregistrée.\nVous serez contacté sous peu.',
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 16,
                    color: Color(0xFF166534),
                    fontWeight: FontWeight.w500,
                  ),
                ),
                const SizedBox(height: 40),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton(
                    onPressed: () {
                      setState(() {
                        _successSubmission = false;
                        _patientVerified = false;
                        _patient = null;
                        _titreController.clear();
                        _descriptionController.clear();
                        _selectedDepartement = null;
                        _selectedType = null;
                      });
                    },
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF10b981),
                      padding: const EdgeInsets.symmetric(vertical: 16),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    child: const Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Icon(Icons.add_circle_outline),
                        SizedBox(width: 8),
                        Text(
                          'Nouvelle Réclamation',
                          style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton(
                    onPressed: () => Navigator.pop(context),
                    style: OutlinedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(vertical: 16),
                      side: const BorderSide(color: Color(0xFF10b981)),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    child: const Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Icon(Icons.exit_to_app, color: Color(0xFF10b981)),
                        SizedBox(width: 8),
                        Text(
                          'Quitter',
                          style: TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.bold,
                            color: Color(0xFF10b981),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildTextField({
    required TextEditingController controller,
    required String label,
    required IconData icon,
    required String hint,
    int maxLines = 1,
    TextInputType? keyboardType,
    String? Function(String?)? validator,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Icon(icon, size: 18, color: const Color(0xFF0ea5e9)),
            const SizedBox(width: 8),
            Text(
              label,
              style: const TextStyle(
                fontSize: 15,
                fontWeight: FontWeight.bold,
                color: Color(0xFF0f172a),
              ),
            ),
            const Text(' *', style: TextStyle(color: Color(0xFFef4444))),
          ],
        ),
        const SizedBox(height: 10),
        TextFormField(
          controller: controller,
          maxLines: maxLines,
          keyboardType: keyboardType,
          validator: validator,
          decoration: InputDecoration(
            hintText: hint,
            filled: true,
            fillColor: Colors.white,
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(14),
              borderSide: const BorderSide(color: Color(0xFFe2e8f0), width: 2),
            ),
            enabledBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(14),
              borderSide: const BorderSide(color: Color(0xFFe2e8f0), width: 2),
            ),
            focusedBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(14),
              borderSide: const BorderSide(color: Color(0xFF0ea5e9), width: 2),
            ),
            errorBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(14),
              borderSide: const BorderSide(color: Color(0xFFef4444), width: 2),
            ),
            contentPadding: const EdgeInsets.all(16),
          ),
        ),
      ],
    );
  }

  Widget _buildDropdown({
    required String label,
    required IconData icon,
    required String? value,
    required List<DropdownMenuItem<String>> items,
    required void Function(String?) onChanged,
    String? Function(String?)? validator,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Icon(icon, size: 18, color: const Color(0xFF0ea5e9)),
            const SizedBox(width: 8),
            Text(
              label,
              style: const TextStyle(
                fontSize: 15,
                fontWeight: FontWeight.bold,
                color: Color(0xFF0f172a),
              ),
            ),
            const Text(' *', style: TextStyle(color: Color(0xFFef4444))),
          ],
        ),
        const SizedBox(height: 10),
        DropdownButtonFormField<String>(
          value: value,
          items: items,
          onChanged: onChanged,
          validator: validator,
          decoration: InputDecoration(
            filled: true,
            fillColor: Colors.white,
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(14),
              borderSide: const BorderSide(color: Color(0xFFe2e8f0), width: 2),
            ),
            enabledBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(14),
              borderSide: const BorderSide(color: Color(0xFFe2e8f0), width: 2),
            ),
            focusedBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(14),
              borderSide: const BorderSide(color: Color(0xFF0ea5e9), width: 2),
            ),
            contentPadding: const EdgeInsets.all(16),
          ),
        ),
      ],
    );
  }

  Widget _buildBadge(String label, String value) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 10,
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label.toUpperCase(),
            style: const TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.bold,
              color: Color(0xFF64748b),
              letterSpacing: 0.5,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            value,
            style: const TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.bold,
              color: Color(0xFF166534),
            ),
          ),
        ],
      ),
    );
  }
}