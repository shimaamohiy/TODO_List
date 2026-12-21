import 'package:flutter/material.dart';
import 'login_screen.dart';
import 'home_screen.dart';
import 'api_service.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await ApiService.initialize();
  runApp(const TodoAgentApp());
}

class TodoAgentApp extends StatelessWidget {
  const TodoAgentApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Flutter TODO AI Agent',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF5520A8)),
        useMaterial3: true,
      ),
      home: ApiService.authToken == null ? const LoginScreen() : const HomeScreen(),
    );
  }
}
