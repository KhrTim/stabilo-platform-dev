import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'state/display_state.dart';
import 'widgets/cog_reticle.dart';
import 'widgets/skeleton_view.dart';
import 'widgets/session_info_bar.dart';

void main() {
  runApp(
    ChangeNotifierProvider(
      create: (_) => DisplayState(),
      child: const DisplayMonitorApp(),
    ),
  );
}

class DisplayMonitorApp extends StatelessWidget {
  const DisplayMonitorApp({super.key});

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
