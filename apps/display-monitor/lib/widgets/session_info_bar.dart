import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/display_state.dart';

const _stateColors = {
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

class SessionInfoBar extends StatelessWidget {
  const SessionInfoBar({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<DisplayState>();
    final sessionState = state.sessionState ?? 'idle';
    final color = _stateColors[sessionState] ?? Colors.white38;

    return Container(
      color: Colors.black54,
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
            decoration: BoxDecoration(
              color: (color as Color).withOpacity(0.2),
              borderRadius: BorderRadius.circular(4),
              border: Border.all(color: color.withOpacity(0.6)),
            ),
            child: Text(
              sessionState.toUpperCase(),
              style: TextStyle(color: color, fontSize: 12, fontWeight: FontWeight.bold),
            ),
          ),
          const SizedBox(width: 12),
          if (state.programId != null)
            Text(state.programId!,
                style: const TextStyle(color: Colors.white70, fontSize: 12)),
          const Spacer(),
          if (state.sessionId != null)
            Text(
              state.sessionId!.substring(0, 8),
              style: const TextStyle(
                  color: Colors.white38, fontSize: 11, fontFamily: 'monospace'),
            ),
        ],
      ),
    );
  }
}
