import 'package:flutter/material.dart';
import 'api_service.dart';
import 'chat_screen.dart';
import 'login_screen.dart';
import 'tasks_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _tab = 0;
  int _tasksVersion = 0;

  Future<void> _logout() async {
    await ApiService.logout();
    if (!mounted) return;
    Navigator.of(context).pushAndRemoveUntil(
      MaterialPageRoute(builder: (_) => const LoginScreen()),
      (_) => false,
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: IndexedStack(
        index: _tab,
        children: [
          TasksScreen(
            key: ValueKey(_tasksVersion),
            onLogout: _logout,
          ),
          ChatScreen(onTasksChanged: () => setState(() => _tasksVersion++)),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (i) => setState(() => _tab = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.checklist), label: 'My Tasks'),
          NavigationDestination(icon: Icon(Icons.smart_toy), label: 'AI Assistant'),
        ],
      ),
    );
  }
}
