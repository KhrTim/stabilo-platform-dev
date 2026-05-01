import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'state/doctor_state.dart';
import 'services/bus_service.dart';
import 'screens/home_screen.dart';

void main() {
  final state = DoctorState();
  final bus   = BusService(state);
  runApp(
    ChangeNotifierProvider.value(
      value: state,
      child: DoctorApp(bus: bus),
    ),
  );
}

class DoctorApp extends StatelessWidget {
  final BusService bus;
  const DoctorApp({super.key, required this.bus});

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
