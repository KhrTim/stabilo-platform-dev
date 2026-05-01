import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/session_fsm.dart';
import '../widgets/session_status_bar.dart';
import '../widgets/program_selector.dart';
import '../widgets/bus_log.dart';
import 'setup_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _navIndex = 0; // 0 = Session, 1 = Setup

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Column(
        children: [
          const SessionStatusBar(),
          Expanded(
            child: Row(
              children: [
                // Navigation rail
                NavigationRail(
                  selectedIndex: _navIndex,
                  onDestinationSelected: (i) => setState(() => _navIndex = i),
                  labelType: NavigationRailLabelType.all,
                  minWidth: 64,
                  destinations: const [
                    NavigationRailDestination(
                      icon: Icon(Icons.monitor_heart_outlined),
                      selectedIcon: Icon(Icons.monitor_heart),
                      label: Text('Session', style: TextStyle(fontSize: 10)),
                    ),
                    NavigationRailDestination(
                      icon: Icon(Icons.settings_outlined),
                      selectedIcon: Icon(Icons.settings),
                      label: Text('Setup', style: TextStyle(fontSize: 10)),
                    ),
                  ],
                ),
                const VerticalDivider(width: 1),
                // Page content
                Expanded(
                  child: _navIndex == 0
                      ? const _SessionView()
                      : const SetupScreen(),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _SessionView extends StatelessWidget {
  const _SessionView();

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        // Left panel: program + session controls
        SizedBox(
          width: 300,
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text('Session', style: Theme.of(context).textTheme.titleLarge),
                const SizedBox(height: 12),
                const ProgramSelector(),
                const SizedBox(height: 24),
                const _SessionControls(),
              ],
            ),
          ),
        ),
        const VerticalDivider(width: 1),
        // Right panel: bus message log
        const Expanded(child: BusLog()),
      ],
    );
  }
}

class _SessionControls extends StatelessWidget {
  const _SessionControls();

  @override
  Widget build(BuildContext context) {
    final fsm = context.watch<SessionFsm>();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text('State: ${fsm.state.name}',
            style: Theme.of(context).textTheme.bodyLarge),
        if (fsm.sessionId != null)
          Text('Session: ${fsm.sessionId!.substring(0, 8)}…',
              style: Theme.of(context).textTheme.bodySmall),
        const SizedBox(height: 16),
        if (fsm.state == SessionState.ready)
          FilledButton(
            onPressed: () => fsm.start(),
            child: const Text('Start Session'),
          ),
        if (fsm.state == SessionState.run)
          Row(children: [
            Expanded(
              child: OutlinedButton(
                onPressed: () => fsm.pause(),
                child: const Text('Pause'),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: FilledButton.tonal(
                style: FilledButton.styleFrom(backgroundColor: Colors.red[900]),
                onPressed: () => fsm.stop(),
                child: const Text('Stop'),
              ),
            ),
          ]),
        if (fsm.state == SessionState.paused)
          Row(children: [
            Expanded(
              child: FilledButton(
                onPressed: () => fsm.resume(),
                child: const Text('Resume'),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: FilledButton.tonal(
                style: FilledButton.styleFrom(backgroundColor: Colors.red[900]),
                onPressed: () => fsm.stop(),
                child: const Text('Stop'),
              ),
            ),
          ]),
        if (fsm.state == SessionState.end)
          FilledButton(
            onPressed: () => fsm.ackEnd(),
            child: const Text('New Session'),
          ),
        if (fsm.state == SessionState.fault)
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: Colors.orange[800]),
            onPressed: () => fsm.reset(),
            child: const Text('Reset Fault'),
          ),
        if (fsm.state == SessionState.estop)
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: Colors.red[800]),
            onPressed: () => fsm.reset(),
            child: const Text('Reset E-Stop'),
          ),
        if (fsm.state == SessionState.idle)
          const Text(
            'Select a program above to begin.',
            style: TextStyle(color: Colors.white54),
          ),
      ],
    );
  }
}
