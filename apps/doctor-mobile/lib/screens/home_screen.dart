import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/doctor_state.dart';
import '../widgets/cog_dial.dart';
import '../widgets/session_controls.dart';
import '../widgets/connection_status_bar.dart';

// Stub program catalog — Phase 4 comes from catalog/programs MQTT topic.
const _programs = [
  ('balance_reach', 'Balance & Reach', '10 min — lower limb stability'),
  ('lateral_sway', 'Lateral Sway Control', '8 min — hip abductors'),
  ('forward_lean', 'Forward Lean Hold', '12 min — anterior tibialis'),
];

class HomeScreen extends StatelessWidget {
  final void Function(String action, {String? programId, String? reason}) onCommand;

  const HomeScreen({super.key, required this.onCommand});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<DoctorState>();

    return Scaffold(
      appBar: AppBar(
        title: const Text('Stabilo — Doctor'),
        bottom: const PreferredSize(
          preferredSize: Size.fromHeight(28),
          child: ConnectionStatusBar(),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            _SessionBadge(state: state),
            const SizedBox(height: 16),
            Text('Program', style: Theme.of(context).textTheme.titleSmall),
            const SizedBox(height: 8),
            for (final (id, name, desc) in _programs)
              Card(
                color: state.selectedProgramId == id
                    ? Theme.of(context).colorScheme.primaryContainer
                    : null,
                child: InkWell(
                  onTap: state.sessionState == 'idle'
                      ? () => context.read<DoctorState>().selectProgram(id)
                      : null,
                  borderRadius: BorderRadius.circular(12),
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(name,
                            style: Theme.of(context)
                                .textTheme
                                .bodyMedium
                                ?.copyWith(fontWeight: FontWeight.bold)),
                        Text(desc,
                            style: Theme.of(context).textTheme.bodySmall),
                      ],
                    ),
                  ),
                ),
              ),
            const SizedBox(height: 16),
            Text('CoG', style: Theme.of(context).textTheme.titleSmall),
            const SizedBox(height: 8),
            const SizedBox(height: 200, child: CogDial()),
            const SizedBox(height: 16),
            Text('Session', style: Theme.of(context).textTheme.titleSmall),
            const SizedBox(height: 8),
            SessionControls(onCommand: onCommand),
          ],
        ),
      ),
    );
  }
}

class _SessionBadge extends StatelessWidget {
  final DoctorState state;
  const _SessionBadge({required this.state});

  @override
  Widget build(BuildContext context) {
    const stateColors = {
      'idle': Colors.white38,
      'setup': Colors.blueGrey,
      'calibrate': Colors.amber,
      'ready': Colors.lightBlue,
      'run': Colors.green,
      'paused': Colors.orange,
      'end': Colors.white54,
      'fault': Colors.red,
      'estop': Colors.redAccent,
    };
    final color = stateColors[state.sessionState] ?? Colors.white38;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        color: (color as Color).withOpacity(0.1),
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: color.withOpacity(0.4)),
      ),
      child: Row(
        children: [
          Text(
            state.sessionState.toUpperCase(),
            style: TextStyle(color: color, fontWeight: FontWeight.bold),
          ),
          if (state.programId != null) ...[
            const SizedBox(width: 8),
            Text(state.programId!,
                style: const TextStyle(color: Colors.white70)),
          ],
          const Spacer(),
          if (state.sessionId != null)
            Text(
              state.sessionId!.length > 8
                  ? state.sessionId!.substring(0, 8)
                  : state.sessionId!,
              style: const TextStyle(
                  color: Colors.white38, fontSize: 11, fontFamily: 'monospace'),
            ),
        ],
      ),
    );
  }
}
