import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:display_monitor/main.dart';
import 'package:display_monitor/state/display_state.dart';

void main() {
  testWidgets('App renders without crashing', (tester) async {
    await tester.pumpWidget(
      ChangeNotifierProvider(
        create: (_) => DisplayState(),
        child: const DisplayMonitorApp(),
      ),
    );
    expect(find.byType(MaterialApp), findsOneWidget);
  });
}
