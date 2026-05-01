import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'state/display_state.dart';
import 'services/bus_service.dart';
import 'widgets/cog_reticle.dart';
import 'widgets/skeleton_view.dart';
import 'widgets/session_info_bar.dart';

void main() {
  final state = DisplayState();
  final bus   = BusService(state);
  runApp(
    ChangeNotifierProvider.value(
      value: state,
      child: DisplayMonitorApp(bus: bus),
    ),
  );
}

class DisplayMonitorApp extends StatelessWidget {
  final BusService bus;
  const DisplayMonitorApp({super.key, required this.bus});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Stabilo Display Monitor',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark(useMaterial3: true).copyWith(
        scaffoldBackgroundColor: Colors.black,
      ),
      home: const _MonitorScreen(),
    );
  }
}

class _MonitorScreen extends StatelessWidget {
  const _MonitorScreen();

  @override
  Widget build(BuildContext context) {
    return const Scaffold(
      body: Column(
        children: [
          SessionInfoBar(),
          Expanded(
            child: Stack(
              children: [
                CogReticle(),
                SkeletonView(),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
