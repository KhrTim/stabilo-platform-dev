import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/doctor_state.dart';

class SessionControls extends StatelessWidget {
  final void Function(String action, {String? programId, String? reason}) onCommand;

  const SessionControls({super.key, required this.onCommand});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<DoctorState>();

    return Column(
      children: [
        Row(
          children: [
            Expanded(
              child: FilledButton.icon(
                onPressed: state.canStart
                    ? () => onCommand('start', programId: state.selectedProgramId)
                    : null,
                icon: const Icon(Icons.play_arrow),
                label: const Text('Start'),
                style: FilledButton.styleFrom(backgroundColor: Colors.green),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: FilledButton.icon(
                onPressed: state.canPause ? () => onCommand('pause') : null,
                icon: const Icon(Icons.pause),
                label: const Text('Pause'),
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Row(
          children: [
            Expanded(
              child: FilledButton.icon(
                onPressed: state.canResume ? () => onCommand('resume') : null,
                icon: const Icon(Icons.play_circle_outline),
                label: const Text('Resume'),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: FilledButton.icon(
                onPressed: state.canStop ? () => onCommand('stop') : null,
                icon: const Icon(Icons.stop),
                label: const Text('Stop'),
                style: FilledButton.styleFrom(backgroundColor: Colors.orange),
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        SizedBox(
          width: double.infinity,
          child: OutlinedButton.icon(
            onPressed: () {
              showDialog(
                context: context,
                builder: (_) => AlertDialog(
                  title: const Text('Emergency Stop'),
                  content: const Text('Immediately halt the platform. Cannot be undone remotely.'),
                  actions: [
                    TextButton(
                        onPressed: () => Navigator.pop(context),
                        child: const Text('Cancel')),
                    FilledButton(
                      onPressed: () {
                        Navigator.pop(context);
                        onCommand('estop', reason: 'doctor_triggered');
                      },
                      style: FilledButton.styleFrom(backgroundColor: Colors.red),
                      child: const Text('E-STOP'),
                    ),
                  ],
                ),
              );
            },
            icon: const Icon(Icons.warning_amber_rounded, color: Colors.redAccent),
            label: const Text('E-Stop', style: TextStyle(color: Colors.redAccent)),
            style: OutlinedButton.styleFrom(side: const BorderSide(color: Colors.redAccent)),
          ),
        ),
      ],
    );
  }
}
