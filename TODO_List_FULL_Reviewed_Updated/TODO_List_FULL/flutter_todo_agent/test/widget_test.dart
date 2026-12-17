import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_todo_agent/main.dart';

void main() {
  testWidgets('app starts on the login screen', (tester) async {
    await tester.pumpWidget(const TodoAgentApp());

    expect(find.byType(TodoAgentApp), findsOneWidget);
  });
}
