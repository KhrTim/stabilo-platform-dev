import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/session_fsm.dart';

class SessionStatusBar extends StatelessWidget {
  const SessionStatusBar({super.key});

  static Color _stateColor(SessionState s) => switch (s) {
        SessionState.idle => Colors.grey,
        SessionState.setup => Colors.blue,
        SessionState.calibrate => Colors.blueAccent,
        SessionState.ready => Colors.green,
        SessionState.run => const Color(0xFF00C8FF),
        SessionState.paused => Colors.orange,
        SessionState.end => Colors.teal,
        SessionState.fault => Colors.deepOrange,
        SessionState.estop => Colors.red,
      };

  @override
  Widget build(BuildContext context) {
    final fsm = context.watch<SessionFsm>();
    final color = _stateColor(fsm.state);
    return Container(
      height: 40,
      color: color.withOpacity(0.15),
      padding: const EdgeInsets.symmetric(horizontal: 16),
      child: Row(
        children: [
          Container(width: 10, height: 10,
              decoration: BoxDecoration(color: color, shape: BoxShape.circle)),
          const SizedBox(width: 8),
          Text(fsm.state.name.toUpperCase(),
              style: TextStyle(color: color, fontWeight: FontWeight.bold,
                  letterSpacing: 1.5, fontSize: 12)),
          if (fsm.programId != null) ...[
            const SizedBox(width: 16),
            Text('Program: ${fsm.programId}',
                style: Theme.of(context).textTheme.bodySmall),
          ],
          const Spacer(),
          Text('Stabilo Platform v0.1', style: Theme.of(context).textTheme.bodySmall),
        ],
      ),
    );
  }
}
