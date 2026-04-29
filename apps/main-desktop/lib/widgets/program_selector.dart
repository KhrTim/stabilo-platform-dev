import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/session_fsm.dart';

// Stub program catalog — Phase 4 this comes from catalog/programs MQTT topic.
const _programs = [
  ('balance_reach', 'Balance & Reach', '10 min — lower limb stability'),
  ('lateral_sway', 'Lateral Sway Control', '8 min — hip abductors'),
  ('forward_lean', 'Forward Lean Hold', '12 min — anterior tibialis'),
];

class ProgramSelector extends StatelessWidget {
  const ProgramSelector({super.key});

  @override
  Widget build(BuildContext context) {
    final fsm = context.watch<SessionFsm>();
    final enabled = fsm.state == SessionState.idle;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text('Program', style: Theme.of(context).textTheme.titleSmall),
        const SizedBox(height: 8),
        for (final (id, name, desc) in _programs)
          Card(
            color: fsm.programId == id
                ? Theme.of(context).colorScheme.primaryContainer
                : null,
            child: InkWell(
              onTap: enabled ? () => fsm.selectProgram(id) : null,
              borderRadius: BorderRadius.circular(12),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(name, style: Theme.of(context).textTheme.bodyMedium
                        ?.copyWith(fontWeight: FontWeight.bold)),
                    Text(desc, style: Theme.of(context).textTheme.bodySmall),
                  ],
                ),
              ),
            ),
          ),
      ],
    );
  }
}
