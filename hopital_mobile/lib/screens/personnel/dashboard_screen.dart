// lib/screens/personnel/dashboard_screen.dart - CORRIGÉ
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';
import '../../providers/auth_provider.dart';
import '../welcome_screen.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({Key? key}) : super(key: key);

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  bool _isLoading = true;
  String? _errorMessage;
  
  // Statistiques
  int _nombreTotal = 0;
  int _nombreOuvertes = 0;
  int _nombreEnCours = 0;
  int _nombreCloturees = 0;
  
  // Réclamations (utilisera stats['recentes'])
  List<dynamic> _reclamations = [];
  
  // Filtres
  String? _selectedStatut;
  String? _selectedPriorite;
  String _searchQuery = '';
  
  final TextEditingController _searchController = TextEditingController();

  @override
  void initState() {
    super.initState();
    _loadDashboardData();
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _loadDashboardData() async {
  setState(() {
    _isLoading = true;
    _errorMessage = null;
  });

  final authProvider = Provider.of<AuthProvider>(context, listen: false);

  try {
    // Utiliser le même client HTTP que pour le login
    final client = AuthProvider.getClient();

final statsResponse = await client.get(
  Uri.parse('http://127.0.0.1:8000/reclamations/api/stats/dashboard/'),
  headers: authProvider.getAuthHeaders(),
);

    print('===== STATS API RESPONSE =====');
    print('Status: ${statsResponse.statusCode}');
    print('Body: ${statsResponse.body}');
    print('Headers sent: ${authProvider.getAuthHeaders()}');
    print('==============================');

    if (statsResponse.statusCode == 200) {
      final statsData = jsonDecode(statsResponse.body);
      final stats = statsData['stats'];

      setState(() {
        // Stats
        _nombreTotal = stats['total'] ?? 0;
        _nombreOuvertes = stats['ouvertes'] ?? 0;
        _nombreEnCours = stats['en_cours'] ?? 0;
        _nombreCloturees = stats['cloturees'] ?? stats['resolues'] ?? 0;
        
        // Réclamations récentes
        _reclamations = stats['recentes'] ?? [];
        
        print('📊 Stats chargées:');
        print('   Total: $_nombreTotal');
        print('   Ouvertes: $_nombreOuvertes');
        print('   En cours: $_nombreEnCours');
        print('   Clôturées: $_nombreCloturees');
        print('   Réclamations: ${_reclamations.length}');
        
        _isLoading = false;
      });
    } else {
      setState(() {
        _errorMessage = 'Erreur ${statsResponse.statusCode}: ${statsResponse.body}';
        _isLoading = false;
      });
    }
  } catch (e) {
    print('❌ ERREUR: $e');
    setState(() {
      _errorMessage = 'Erreur de connexion: $e';
      _isLoading = false;
    });
  }
}
  List<dynamic> get _filteredReclamations {
    return _reclamations.where((r) {
      bool matchesSearch = _searchQuery.isEmpty ||
          r['titre'].toString().toLowerCase().contains(_searchQuery.toLowerCase()) ||
          (r['patient_nom']?.toString() ?? '').toLowerCase().contains(_searchQuery.toLowerCase());
      
      bool matchesStatut = _selectedStatut == null || r['statut'] == _selectedStatut;
      bool matchesPriorite = _selectedPriorite == null || r['priorite'] == _selectedPriorite;
      
      return matchesSearch && matchesStatut && matchesPriorite;
    }).toList();
  }

  void _resetFilters() {
    setState(() {
      _selectedStatut = null;
      _selectedPriorite = null;
      _searchQuery = '';
      _searchController.clear();
    });
  }

  @override
  Widget build(BuildContext context) {
    final authProvider = Provider.of<AuthProvider>(context);

    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: AppBar(
        title: const Text('Tableau de bord'),
        elevation: 0,
        backgroundColor: const Color(0xFF164e63),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: _loadDashboardData,
          ),
          PopupMenuButton<String>(
            icon: const Icon(Icons.person_outline),
            offset: const Offset(0, 50),
            itemBuilder: (context) => <PopupMenuEntry<String>>[
              const PopupMenuItem<String>(
                value: 'profile',
                child: Row(
                  children: [
                    Icon(Icons.person, color: Color(0xFF164e63)),
                    SizedBox(width: 12),
                    Text('Mon profil'),
                  ],
                ),
              ),
              const PopupMenuDivider(),
              const PopupMenuItem<String>(
                value: 'logout',
                child: Row(
                  children: [
                    Icon(Icons.logout, color: Colors.red),
                    SizedBox(width: 12),
                    Text('Déconnexion'),
                  ],
                ),
              ),
            ],
            onSelected: (value) {
              if (value == 'logout') {
                authProvider.logout();
                if (!mounted) return;
                Navigator.pushReplacement(
                  context,
                  MaterialPageRoute(builder: (_) => WelcomeScreen()),
                );
              }
            },
          ),
        ],
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : _errorMessage != null
              ? _buildErrorWidget()
              : RefreshIndicator(
                  onRefresh: _loadDashboardData,
                  child: SingleChildScrollView(
                    physics: const AlwaysScrollableScrollPhysics(),
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        _buildWelcomeHeader(authProvider),
                        const SizedBox(height: 24),
                        _buildStatsCards(),
                        const SizedBox(height: 24),
                        _buildFilterSection(),
                        const SizedBox(height: 24),
                        _buildReclamationsTable(),
                      ],
                    ),
                  ),
                ),
    );
  }

  Widget _buildErrorWidget() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const Icon(Icons.error_outline, size: 64, color: Colors.red),
          const SizedBox(height: 16),
          Text(_errorMessage!, style: const TextStyle(fontSize: 16)),
          const SizedBox(height: 24),
          ElevatedButton.icon(
            onPressed: _loadDashboardData,
            icon: const Icon(Icons.refresh),
            label: const Text('Réessayer'),
          ),
        ],
      ),
    );
  }

  Widget _buildWelcomeHeader(AuthProvider authProvider) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [Color(0xFF164e63), Color(0xFF0c4a6e)],
        ),
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.1),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: Colors.white.withOpacity(0.2),
              borderRadius: BorderRadius.circular(12),
            ),
            child: const Icon(Icons.person, size: 32, color: Colors.white),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Bienvenue,',
                  style: TextStyle(color: Colors.white70, fontSize: 14),
                ),
                Text(
                  authProvider.userName ?? 'Utilisateur',
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 20,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                Text(
                  (authProvider.userRole ?? 'Personnel').toUpperCase(),
                  style: const TextStyle(color: Colors.white70, fontSize: 12),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildStatsCards() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Statistiques',
          style: TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.bold,
            color: Color(0xFF1e293b),
          ),
        ),
        const SizedBox(height: 12),
        GridView.count(
          crossAxisCount: 2,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          mainAxisSpacing: 12,
          crossAxisSpacing: 12,
          childAspectRatio: 1.5,
          children: [
            _buildStatCard(
              'Total',
              _nombreTotal.toString(),
              const Color(0xFF0ea5e9),
              Icons.list_alt,
            ),
            _buildStatCard(
              'Ouvertes',
              _nombreOuvertes.toString(),
              const Color(0xFFef4444),
              Icons.error_outline,
            ),
            _buildStatCard(
              'En cours',
              _nombreEnCours.toString(),
              const Color(0xFFf59e0b),
              Icons.hourglass_empty,
            ),
            _buildStatCard(
              'Résolues',
              _nombreCloturees.toString(),
              const Color(0xFF10b981),
              Icons.check_circle,
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildStatCard(String title, String value, Color color, IconData icon) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFE2E8F0)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 10,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: color.withOpacity(0.1),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(icon, color: color, size: 28),
          ),
          const SizedBox(height: 12),
          Text(
            value,
            style: TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.bold,
              color: color,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            title,
            style: const TextStyle(
              fontSize: 12,
              color: Color(0xFF64748b),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildFilterSection() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xFFE2E8F0)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Filtres',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                  color: Color(0xFF1e293b),
                ),
              ),
              TextButton.icon(
                onPressed: _resetFilters,
                icon: const Icon(Icons.clear, size: 16),
                label: const Text('Réinitialiser'),
              ),
            ],
          ),
          const SizedBox(height: 16),
          TextField(
            controller: _searchController,
            decoration: InputDecoration(
              hintText: 'Rechercher...',
              prefixIcon: const Icon(Icons.search),
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(8),
              ),
              contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
            ),
            onChanged: (value) {
              setState(() {
                _searchQuery = value;
              });
            },
          ),
          const SizedBox(height: 12),
          _buildFilterDropdown(
            'Statut',
            _selectedStatut,
            [
              {'value': 'OUVERTE', 'label': 'Ouverte'},
              {'value': 'EN_COURS', 'label': 'En cours'},
              {'value': 'CLOTUREE', 'label': 'Clôturée'},
              {'value': 'REJETEE', 'label': 'Rejetée'},
            ],
            (value) => setState(() => _selectedStatut = value),
          ),
          const SizedBox(height: 12),
          _buildFilterDropdown(
            'Priorité',
            _selectedPriorite,
            [
              {'value': 'URGENTE', 'label': 'Urgente'},
              {'value': 'NORMALE', 'label': 'Normale'},
              {'value': 'BASSE', 'label': 'Basse'},
            ],
            (value) => setState(() => _selectedPriorite = value),
          ),
        ],
      ),
    );
  }

  Widget _buildFilterDropdown(
    String label,
    String? value,
    List<Map<String, String>> options,
    Function(String?) onChanged,
  ) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: const TextStyle(
            fontSize: 13,
            fontWeight: FontWeight.w600,
            color: Color(0xFF1e293b),
          ),
        ),
        const SizedBox(height: 6),
        DropdownButtonFormField<String>(
          value: value,
          decoration: InputDecoration(
            contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(8),
            ),
          ),
          hint: Text('Tous les ${label.toLowerCase()}'),
          items: options.map((option) {
            return DropdownMenuItem<String>(
              value: option['value'],
              child: Text(option['label']!),
            );
          }).toList(),
          onChanged: onChanged,
        ),
      ],
    );
  }

  Widget _buildReclamationsTable() {
    final filteredList = _filteredReclamations;

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xFFE2E8F0)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Réclamations récentes',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                  color: Color(0xFF1e293b),
                ),
              ),
              Text(
                '${filteredList.length} résultat(s)',
                style: const TextStyle(
                  fontSize: 14,
                  color: Color(0xFF64748b),
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          filteredList.isEmpty
              ? _buildEmptyState()
              : ListView.builder(
                  shrinkWrap: true,
                  physics: const NeverScrollableScrollPhysics(),
                  itemCount: filteredList.length,
                  itemBuilder: (context, index) {
                    final reclamation = filteredList[index];
                    return _buildReclamationCard(reclamation);
                  },
                ),
        ],
      ),
    );
  }

  Widget _buildEmptyState() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(40),
        child: Column(
          children: [
            Icon(Icons.inbox_outlined, size: 64, color: Colors.grey.shade400),
            const SizedBox(height: 16),
            Text(
              'Aucune réclamation',
              style: TextStyle(fontSize: 16, color: Colors.grey.shade600),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildReclamationCard(Map<String, dynamic> reclamation) {
    Color getStatutColor(String statut) {
      switch (statut.toUpperCase()) {
        case 'OUVERTE':
          return const Color(0xFFef4444);
        case 'EN_COURS':
          return const Color(0xFFf59e0b);
        case 'CLOTUREE':
          return const Color(0xFF10b981);
        default:
          return Colors.grey;
      }
    }

    final statut = reclamation['statut'] ?? 'OUVERTE';
    final color = getStatutColor(statut);

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      elevation: 2,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    '#${reclamation['id']} - ${reclamation['titre']}',
                    style: const TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.bold,
                    ),
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: color.withOpacity(0.1),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: color, width: 1),
                  ),
                  child: Text(
                    reclamation['statut_display'] ?? statut,
                    style: TextStyle(
                      fontSize: 10,
                      fontWeight: FontWeight.bold,
                      color: color,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              'Patient: ${reclamation['patient_nom'] ?? 'N/A'}',
              style: const TextStyle(fontSize: 12, color: Color(0xFF64748b)),
            ),
            const SizedBox(height: 4),
            Text(
              'Département: ${reclamation['departement_nom'] ?? 'N/A'}',
              style: const TextStyle(fontSize: 12, color: Color(0xFF64748b)),
            ),
            const SizedBox(height: 4),
            Row(
              children: [
                Icon(Icons.local_offer, size: 12, color: Colors.grey.shade500),
                const SizedBox(width: 4),
                Text(
                  reclamation['type_reclamation'] ?? 'N/A',
                  style: const TextStyle(fontSize: 11, color: Color(0xFF64748b)),
                ),
                const SizedBox(width: 12),
                Icon(Icons.flag, size: 12, color: Colors.grey.shade500),
                const SizedBox(width: 4),
                Text(
                  reclamation['priorite_display'] ?? reclamation['priorite'] ?? 'N/A',
                  style: const TextStyle(fontSize: 11, color: Color(0xFF64748b)),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}