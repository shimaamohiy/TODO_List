import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:flutter_todo_agent/api_service.dart';
import 'package:flutter_todo_agent/chat_screen.dart';

/// JSON response encoded as UTF-8 (like the real FastAPI server).
/// Without this, package:http encodes the body as latin1 and Arabic text fails.
http.Response jsonOk(Map<String, dynamic> body) => http.Response.bytes(
      utf8.encode(jsonEncode(body)),
      200,
      headers: {'content-type': 'application/json; charset=utf-8'},
    );

Future<void> sendText(WidgetTester tester, String text) async {
  await tester.enterText(find.byKey(const Key('chat_input')), text);
  await tester.tap(find.byKey(const Key('send_button')));
  await tester.pumpAndSettle();
}

void main() {
  Widget app({VoidCallback? onTasksChanged}) => MaterialApp(
        home: ChatScreen(onTasksChanged: onTasksChanged),
      );

  testWidgets('shows the greeting on start', (tester) async {
    await tester.pumpWidget(app());

    expect(find.textContaining('Flutter TODO Agent'), findsOneWidget);
  });

  testWidgets('sending a message shows the agent reply and notifies tasks',
      (tester) async {
    ApiService.client = MockClient((_) async => jsonOk({
          'response': 'تمت إضافة المهمة',
          'tools_used': ['create_task'],
        }));
    var tasksChanged = false;

    await tester.pumpWidget(app(onTasksChanged: () => tasksChanged = true));
    await sendText(tester, 'أضف مهمة');

    expect(find.text('أضف مهمة'), findsOneWidget);
    expect(find.text('تمت إضافة المهمة'), findsOneWidget);
    expect(tasksChanged, isTrue);
  });

  testWidgets('shows an error bubble when the server fails', (tester) async {
    ApiService.client = MockClient((_) async => http.Response('x', 500));

    await tester.pumpWidget(app());
    await sendText(tester, 'hello');

    expect(find.textContaining('Server error'), findsOneWidget);
  });

  testWidgets('second request carries the first turn as history',
      (tester) async {
    final bodies = <Map<String, dynamic>>[];
    ApiService.client = MockClient((request) async {
      bodies.add(jsonDecode(request.body));
      return jsonOk({'response': 'added', 'tools_used': []});
    });

    await tester.pumpWidget(app());
    await sendText(tester, 'add milk');
    await sendText(tester, 'make it high');

    expect(bodies[0]['history'], isEmpty);
    expect(bodies[1]['history'], [
      {'role': 'user', 'text': 'add milk'},
      {'role': 'agent', 'text': 'added'},
    ]);
  });

  testWidgets('delete confirmation buttons appear and send the confirmation',
      (tester) async {
    final messages = <String>[];
    ApiService.client = MockClient((request) async {
      messages.add(jsonDecode(request.body)['message']);
      final first = messages.length == 1;
      return jsonOk({
        'response': first ? 'هل تريد حذف المهمة؟' : 'تم الحذف',
        'tools_used': ['delete_task'],
        'needs_confirmation': first,
      });
    });

    await tester.pumpWidget(app());
    await sendText(tester, 'احذف مهمة الجيم');

    expect(find.byKey(const Key('confirm_delete_button')), findsOneWidget);

    await tester.tap(find.byKey(const Key('confirm_delete_button')));
    await tester.pumpAndSettle();

    expect(messages.last, ChatScreen.confirmDeleteText);
    expect(find.byKey(const Key('confirm_delete_button')), findsNothing);
    expect(find.text('تم الحذف'), findsOneWidget);
  });
}
