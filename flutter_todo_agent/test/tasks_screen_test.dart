import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:flutter_todo_agent/api_service.dart';
import 'package:flutter_todo_agent/tasks_screen.dart';

void main() {
  late List<http.Request> writes;

  setUp(() {
    writes = [];
    ApiService.client = MockClient((request) async {
      if (request.method != 'GET') {
        writes.add(request);
        return http.Response('{}', request.method == 'POST' ? 201 : 200);
      }
      return http.Response(
        jsonEncode([
          {
            'id': 1,
            'title': 'Milk',
            'description': '',
            'priority': 'Low',
            'category': 'Shopping',
            'due_date': null,
            'is_completed': false,
          },
          {
            'id': 2,
            'title': 'Gym',
            'description': '',
            'priority': 'High',
            'category': 'Health',
            'due_date': DateTime(2030, 5, 1, 17).millisecondsSinceEpoch,
            'is_completed': true,
          },
        ]),
        200,
      );
    });
  });

  Future<void> open(WidgetTester tester) async {
    await tester.pumpWidget(const MaterialApp(home: TasksScreen()));
    await tester.pumpAndSettle();
  }

  testWidgets('search narrows the list', (tester) async {
    await open(tester);
    expect(find.text('Gym'), findsOneWidget);

    await tester.enterText(find.byType(TextField).first, 'milk');
    await tester.pumpAndSettle();

    expect(find.text('Milk'), findsOneWidget);
    expect(find.text('Gym'), findsNothing);
  });

  testWidgets('shows the due date only when there is one', (tester) async {
    await open(tester);

    expect(find.text('High • Health • Due 2030-05-01 17:00'), findsOneWidget);
    expect(find.text('Low • Shopping'), findsOneWidget);
  });

  testWidgets('ticking a task sends the new state to the server',
      (tester) async {
    await open(tester);

    await tester.tap(find.descendant(
      of: find.byKey(const Key('task_1')),
      matching: find.byType(Checkbox),
    ));
    await tester.pumpAndSettle();

    expect(writes.single.method, 'PATCH');
    expect(writes.single.url.path, '/tasks/1');
    expect(jsonDecode(writes.single.body), {'is_completed': true});
  });

  testWidgets('a task with an unknown category can be edited', (tester) async {
    await open(tester);

    await tester.tap(find.descendant(
      of: find.byKey(const Key('task_1')),
      matching: find.byType(PopupMenuButton<String>),
    ));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Edit'));
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(jsonDecode(writes.single.body)['category'], 'Shopping');
  });

  testWidgets('an empty title is rejected and the dialog stays open',
      (tester) async {
    await open(tester);

    await tester.tap(find.byType(FloatingActionButton));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();

    expect(find.text('A title is required'), findsOneWidget);
    expect(find.byType(AlertDialog), findsOneWidget);
    expect(writes, isEmpty);
  });
}
