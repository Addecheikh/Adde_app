
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:gestion_reclamations_hopital/providers/reclamation_provider.dart';

class ListeReclamationsScreen extends StatelessWidget {
  const ListeReclamationsScreen({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Liste des Réclamations'),
      ),
      body: Consumer<ReclamationProvider>(
        builder: (context, provider, child) {
          if (provider.isLoading) {
            return const Center(child: CircularProgressIndicator());
          }

          if (provider.reclamations.isEmpty) {
            return const Center(
              child: Text('Aucune réclamation'),
            );
          }

          return ListView.builder(
            padding: const EdgeInsets.all(16),
            itemCount: provider.reclamations.length,
            itemBuilder: (context, index) {
              final reclamation = provider.reclamations[index];
              return Card(
                margin: const EdgeInsets.only(bottom: 12),
                child: ListTile(
                  title: Text(reclamation['titre'] ?? ''),
                  subtitle: Text(reclamation['description'] ?? ''),
                  trailing: Chip(
                    label: Text(reclamation['statut'] ?? ''),
                  ),
                ),
              );
            },
          );
        },
      ),
    );
  }
}