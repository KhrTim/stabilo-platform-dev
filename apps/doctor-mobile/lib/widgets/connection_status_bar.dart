import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/doctor_state.dart';

class ConnectionStatusBar extends StatelessWidget {
  const ConnectionStatusBar({super.key});

  @override
  Widget build(BuildContext context) {
    final status = context.watch<DoctorState>().connectionStatus;
    final (label, color) = switch (status) {
      ConnectionStatus.connected    => ('Connected', Colors.green),
      ConnectionStatus.connecting   => ('Connecting…', Colors.amber),
      ConnectionStatus.disconnected => ('Disconnected', Colors.red),
      ConnectionStatus.error        => ('Error', Colors.redAccent),
    };

    return Container(
      color: Colors.black54,
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
      child: Row(
        children: [
          Container(
            width: 8, height: 8,
            decoration: BoxDecoration(color: color, shape: BoxShape.circle),
          ),
          const SizedBox(width: 8),
          Text(label, style: TextStyle(color: color, fontSize: 12)),
        ],
      ),
    );
  }
}
