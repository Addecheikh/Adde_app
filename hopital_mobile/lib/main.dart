import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

// Imports via le package
import 'package:gestion_reclamations_hopital/providers/auth_provider.dart';
import 'package:gestion_reclamations_hopital/providers/reclamation_provider.dart';
import 'package:gestion_reclamations_hopital/screens/personnel/login_screen.dart';  // Chemin corrigé

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider<AuthProvider>(
          create: (_) => AuthProvider(),
        ),
        ChangeNotifierProvider<ReclamationProvider>(
          create: (_) => ReclamationProvider(),
        ),
      ],
      child: MaterialApp(
        title: 'Hôpital Central',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(
          primarySwatch: Colors.blue,
          primaryColor: const Color(0xFF164e63),
          scaffoldBackgroundColor: const Color(0xFFF8FAFC),
          colorScheme: ColorScheme.fromSeed(
            seedColor: const Color(0xFF10b981),
          ),
          appBarTheme: const AppBarTheme(
            backgroundColor: Color(0xFF164e63),
            foregroundColor: Colors.white,
            elevation: 0,
            centerTitle: true,
          ),
        ),
        home: LoginScreen(), // Page de login
      ),
    );
  }
}