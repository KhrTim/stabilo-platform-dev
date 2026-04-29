import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:main_desktop/main.dart';
import 'package:main_desktop/state/session_fsm.dart';

void main() {
  testWidgets('App renders without crashing', (tester) async {
    await tester.pumpWidget(
      ChangeNotifierProvider(
        create: (_) => SessionFsm(),
        child: const StabiloApp(),
      ),
    );
    expect(find.byType(MaterialApp), findsOneWidget);
  });
}
