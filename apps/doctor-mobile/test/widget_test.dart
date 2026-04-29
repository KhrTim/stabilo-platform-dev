import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:doctor_mobile/main.dart';
import 'package:doctor_mobile/state/doctor_state.dart';

void main() {
  testWidgets('App renders without crashing', (tester) async {
    await tester.pumpWidget(
      ChangeNotifierProvider(
        create: (_) => DoctorState(),
        child: const DoctorApp(),
      ),
    );
    expect(find.byType(MaterialApp), findsOneWidget);
  });
}
