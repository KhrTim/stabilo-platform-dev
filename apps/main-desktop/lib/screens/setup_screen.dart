import 'package:flutter/material.dart';
import '../widgets/calibration_panel.dart';
import '../widgets/services_panel.dart';

class SetupScreen extends StatelessWidget {
  const SetupScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Left: service launcher (compact fixed width)
        SizedBox(
          width: 320,
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: const [
                ServicesPanel(),
              ],
            ),
          ),
        ),
        const VerticalDivider(width: 1),
        // Right: calibration wizard (scrollable)
        Expanded(
          child: Scrollbar(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: const CalibrationPanel(),
            ),
          ),
        ),
      ],
    );
  }
}
