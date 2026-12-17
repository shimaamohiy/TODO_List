import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

/// Centralized API client shared by the Flutter screens.
class ApiService {
  /// Override at run time:
  /// flutter run --dart-define=API_BASE_URL=http://192.168.x.x:8000
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://192.168.100.10:8000',
  );

  static const Duration requestTimeout = Duration(seconds: 25);
  static const Duration agentTimeout = Duration(seconds: 60);
  static const String _tokenKey = 'todo_access_token';

  static String? authToken;
  static String? lastError;
  static http.Client client = http.Client();

  static Map<String, String> get _headers => {
        'Accept': 'application/json',
        'Content-Type': 'application/json; charset=utf-8',
        if (authToken != null && authToken!.isNotEmpty)
          'Authorization': 'Bearer $authToken',
      };

  static Future<void> initialize() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      authToken = prefs.getString(_tokenKey);
    } catch (_) {
      // Unit tests and unsupported platforms may not register this plugin.
      authToken ??= null;
    }
  }

  static Future<void> _saveToken(String token) async {
    authToken = token;
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(_tokenKey, token);
    } catch (_) {
      // Keep the session active in memory if persistence is unavailable.
    }
  }

  static Future<void> logout() async {
    authToken = null;
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.remove(_tokenKey);
    } catch (_) {
      // The in-memory token is still cleared.
    }
  }

  static String _errorFromResponse(http.Response response) {
    try {
      final decoded = jsonDecode(utf8.decode(response.bodyBytes));
      if (decoded is Map<String, dynamic>) {
        final detail = decoded['detail'];
        if (detail is String && detail.isNotEmpty) return detail;
        if (detail is List) {
          return detail.map((e) => e['msg'] ?? e.toString()).join('\n');
        }
      }
    } catch (_) {
      // Fall through to the status-based message.
    }
    switch (response.statusCode) {
      case 400:
        return 'The request is not valid.';
      case 401:
        return 'Incorrect email or password.';
      case 403:
        return 'You are not allowed to do this.';
      case 404:
        return 'Not found.';
      case 409:
        return 'This email is already registered.';
      case 422:
        return 'Check the details you entered and try again.';
      case 500:
        return 'Server error. Check the backend window.';
      default:
        return 'Request failed (HTTP ${response.statusCode}).';
    }
  }

  static String _errorFromException(Object error) {
    if (error is TimeoutException) {
      return 'The server did not respond. Make sure the backend is running.';
    }
    if (error is http.ClientException) {
      return 'Cannot reach the server. Check the computer IP address, the Wi-Fi and the firewall.';
    }
    return 'Connection error: $error';
  }

  static Future<bool> login(String email, String password) async {
    lastError = null;
    try {
      final response = await client
          .post(
            Uri.parse('$baseUrl/auth/login'),
            headers: {'Content-Type': 'application/x-www-form-urlencoded'},
            body: {'username': email.trim(), 'password': password},
          )
          .timeout(requestTimeout);

      if (response.statusCode == 200) {
        final data = jsonDecode(utf8.decode(response.bodyBytes));
        final token = data['access_token'];
        if (token is! String || token.isEmpty) {
          lastError = 'The server did not return a login token.';
          return false;
        }
        await _saveToken(token);
        return true;
      }
      lastError = _errorFromResponse(response);
      return false;
    } catch (e) {
      lastError = _errorFromException(e);
      return false;
    }
  }

  static Future<bool> register(
    String fullName,
    String email,
    String password,
  ) async {
    lastError = null;
    try {
      final response = await client
          .post(
            Uri.parse('$baseUrl/auth/register'),
            headers: _headers,
            body: jsonEncode({
              'full_name': fullName.trim(),
              'email': email.trim(),
              'password': password,
            }),
          )
          .timeout(requestTimeout);

      if (response.statusCode == 201) return true;
      lastError = _errorFromResponse(response);
      return false;
    } catch (e) {
      lastError = _errorFromException(e);
      return false;
    }
  }

  static Future<List<dynamic>> getTasks() async {
    lastError = null;
    try {
      final response = await client
          .get(Uri.parse('$baseUrl/tasks'), headers: _headers)
          .timeout(requestTimeout);
      if (response.statusCode == 200) {
        final data = jsonDecode(utf8.decode(response.bodyBytes));
        return data is List ? data : <dynamic>[];
      }
      lastError = _errorFromResponse(response);
      return [];
    } catch (e) {
      lastError = _errorFromException(e);
      return [];
    }
  }

  static Future<bool> createTask({
    required String title,
    String description = '',
    String priority = 'Medium',
    String category = 'Personal',
    int? dueDate,
  }) async {
    lastError = null;
    try {
      final response = await client
          .post(
            Uri.parse('$baseUrl/tasks'),
            headers: _headers,
            body: jsonEncode({
              'title': title.trim(),
              'description': description.trim(),
              'priority': priority,
              'category': category,
              'due_date': dueDate,
            }),
          )
          .timeout(requestTimeout);
      if (response.statusCode == 201) return true;
      lastError = _errorFromResponse(response);
      return false;
    } catch (e) {
      lastError = _errorFromException(e);
      return false;
    }
  }

  static Future<bool> setTaskCompleted(int taskId, bool completed) async {
    lastError = null;
    try {
      final response = await client
          .patch(
            Uri.parse('$baseUrl/tasks/$taskId'),
            headers: _headers,
            body: jsonEncode({'is_completed': completed}),
          )
          .timeout(requestTimeout);
      if (response.statusCode == 200) return true;
      lastError = _errorFromResponse(response);
      return false;
    } catch (e) {
      lastError = _errorFromException(e);
      return false;
    }
  }

  static Future<bool> updateTask(
    int taskId, {
    required String title,
    String description = '',
    String priority = 'Medium',
    String category = 'Personal',
    int? dueDate,
  }) async {
    lastError = null;
    try {
      final response = await client
          .patch(
            Uri.parse('$baseUrl/tasks/$taskId'),
            headers: _headers,
            body: jsonEncode({
              'title': title.trim(),
              'description': description.trim(),
              'priority': priority,
              'category': category,
              'due_date': dueDate,
            }),
          )
          .timeout(requestTimeout);
      if (response.statusCode == 200) return true;
      lastError = _errorFromResponse(response);
      return false;
    } catch (e) {
      lastError = _errorFromException(e);
      return false;
    }
  }

  static Future<bool> deleteTask(int taskId) async {
    lastError = null;
    try {
      final response = await client
          .delete(
            Uri.parse('$baseUrl/tasks/$taskId'),
            headers: _headers,
          )
          .timeout(requestTimeout);
      if (response.statusCode == 204) return true;
      lastError = _errorFromResponse(response);
      return false;
    } catch (e) {
      lastError = _errorFromException(e);
      return false;
    }
  }

  static Future<Map<String, dynamic>?> sendAgentMessage(
    String message, {
    List<Map<String, String>> history = const [],
  }) async {
    lastError = null;
    try {
      final response = await client
          .post(
            Uri.parse('$baseUrl/agent/chat'),
            headers: _headers,
            body: jsonEncode({'message': message, 'history': history}),
          )
          .timeout(agentTimeout);
      if (response.statusCode == 200) {
        final data = jsonDecode(utf8.decode(response.bodyBytes));
        return data is Map<String, dynamic> ? data : null;
      }
      lastError = _errorFromResponse(response);
      return null;
    } catch (e) {
      lastError = _errorFromException(e);
      return null;
    }
  }
}
