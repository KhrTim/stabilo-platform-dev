import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'state/session_fsm.dart';
import 'state/calibration_state.dart';
import 'state/services_state.dart';
import 'screens/home_screen.dart';

void main() {
  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => SessionFsm()),
        ChangeNotifierProvider(create: (_) => CalibrationState()),
        ChangeNotifierProvider(create: (_) => ServicesState()),
      ],
      child: const StabiloApp(),
    ),
  );
}

class StabiloApp extends StatelessWidget {
  const StabiloApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Stabilo Platform',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark(useMaterial3: true).copyWith(
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF00C8FF),
          brightness: Brightness.dark,
        ),
      ),
      home: const HomeScreen(),
    );
  }
}
