import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'state/doctor_state.dart';
import 'screens/home_screen.dart';

void main() {
  runApp(
    ChangeNotifierProvider(
      create: (_) => DoctorState(),
      child: const DoctorApp(),
    ),
  );
}

class DoctorApp extends StatelessWidget {
  const DoctorApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Stabilo Doctor',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark(useMaterial3: true).copyWith(
        colorScheme: ColorScheme.fromSeed(
            seedColor: Colors.teal, brightness: Brightness.dark),
      ),
      home: HomeScreen(
        onCommand: (action, {programId, reason}) {
          // TODO Phase 1: wire to MQTT cold bus
          debugPrint('cmd: $action prog=$programId reason=$reason');
        },
      ),
    );
  }
}
