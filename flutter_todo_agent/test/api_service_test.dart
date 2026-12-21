import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:flutter_todo_agent/api_service.dart';

void main() {
  setUp(() {
    ApiService.authToken = null;
  });

  test('login stores the token on success', () async {
    ApiService.client = MockClient((request) async {
      expect(request.url.path, '/auth/login');
      return http.Response(jsonEncode({'access_token': 'abc'}), 200);
    });

    final ok = await ApiService.login('a@b.com', 'password123');

    expect(ok, isTrue);
    expect(ApiService.authToken, 'abc');
  });

  test('login returns false for wrong credentials', () async {
    ApiService.client = MockClient((_) async => http.Response('{}', 401));

    expect(await ApiService.login('a@b.com', 'bad'), isFalse);
    expect(ApiService.authToken, isNull);
  });

  test('login returns false when the server is unreachable', () async {
    ApiService.client = MockClient((_) async => throw Exception('offline'));

    expect(await ApiService.login('a@b.com', 'pw'), isFalse);
  });

  test('register exposes duplicate-email error returned by the backend', () async {
    ApiService.client = MockClient((request) async {
      expect(request.url.path, '/auth/register');
      return http.Response(
        jsonEncode({'detail': 'Email already registered'}),
        409,
      );
    });

    final ok = await ApiService.register('Test User', 'a@b.com', 'password123');

    expect(ok, isFalse);
    expect(ApiService.lastError, 'Email already registered');
  });

  test('createTask sends the task payload and accepts 201', () async {
    late http.Request captured;
    ApiService.authToken = 'token';
    ApiService.client = MockClient((request) async {
      captured = request;
      return http.Response('{}', 201);
    });

    final ok = await ApiService.createTask(
      title: 'Study',
      priority: 'High',
      category: 'Study',
    );

    expect(ok, isTrue);
    expect(captured.url.path, '/tasks');
    expect(captured.headers['Authorization'], 'Bearer token');
    expect(jsonDecode(captured.body)['title'], 'Study');
  });

  test('updateTask sends PATCH with the updated fields', () async {
    late http.Request captured;
    ApiService.authToken = 'token';
    ApiService.client = MockClient((request) async {
      captured = request;
      return http.Response('{}', 200);
    });

    final ok = await ApiService.updateTask(
      7,
      title: 'Updated',
      priority: 'High',
      category: 'Work',
    );

    expect(ok, isTrue);
    expect(captured.method, 'PATCH');
    expect(captured.url.path, '/tasks/7');
    expect(jsonDecode(captured.body)['priority'], 'High');
  });

  test('sendAgentMessage sends token, message and history', () async {
    ApiService.authToken = 'tok';
    late http.Request captured;
    ApiService.client = MockClient((request) async {
      captured = request;
      return http.Response(
        jsonEncode({'response': 'done', 'tools_used': []}),
        200,
      );
    });

    final res = await ApiService.sendAgentMessage(
      'make it high',
      history: [
        {'role': 'user', 'text': 'add milk'},
        {'role': 'agent', 'text': 'added'},
      ],
    );

    expect(res!['response'], 'done');
    expect(captured.url.path, '/agent/chat');
    expect(captured.headers['Authorization'], 'Bearer tok');
    final body = jsonDecode(captured.body);
    expect(body['message'], 'make it high');
    expect(body['history'], hasLength(2));
  });

  test('sendAgentMessage returns null on server error', () async {
    ApiService.client = MockClient((_) async => http.Response('boom', 500));

    expect(await ApiService.sendAgentMessage('hi'), isNull);
  });

  test('getTasks decodes the task list and returns [] on failure', () async {
    ApiService.client = MockClient((_) async => http.Response(
          jsonEncode([
            {'id': 1, 'title': 'مذاكرة'}
          ]),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        ));
    expect(await ApiService.getTasks(), hasLength(1));

    ApiService.client = MockClient((_) async => http.Response('x', 500));
    expect(await ApiService.getTasks(), isEmpty);
  });
}
