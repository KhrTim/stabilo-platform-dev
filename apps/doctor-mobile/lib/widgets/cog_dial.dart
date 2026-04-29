import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/doctor_state.dart';

class CogDial extends StatelessWidget {
  const CogDial({super.key});

  @override
  Widget build(BuildContext context) {
    final cog = context.watch<DoctorState>().cog;
    return AspectRatio(
      aspectRatio: 1,
      child: CustomPaint(
        painter: _DialPainter(cog: cog),
        child: cog == null
            ? const Center(
                child: Text('No data',
                    style: TextStyle(color: Colors.white38, fontSize: 12)))
            : Align(
                alignment: Alignment.bottomCenter,
                child: Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Text(
                    '${cog.weightKg.toStringAsFixed(1)} kg',
                    style: const TextStyle(color: Colors.white70, fontSize: 11),
                  ),
                ),
              ),
      ),
    );
  }
}

class _DialPainter extends CustomPainter {
  final DoctorCogData? cog;
  const _DialPainter({this.cog});

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final r = size.shortestSide / 2 - 4;

    canvas.drawCircle(center, r, Paint()..color = Colors.white10..style = PaintingStyle.fill);
    canvas.drawCircle(center, r, Paint()..color = Colors.white24..style = PaintingStyle.stroke..strokeWidth = 1);

    for (final frac in [0.33, 0.66]) {
      canvas.drawCircle(center, r * frac,
          Paint()..color = Colors.white12..style = PaintingStyle.stroke..strokeWidth = 0.5);
    }

    // Cross
    final p = Paint()..color = Colors.white12..strokeWidth = 0.5;
    canvas.drawLine(Offset(center.dx, center.dy - r), Offset(center.dx, center.dy + r), p);
    canvas.drawLine(Offset(center.dx - r, center.dy), Offset(center.dx + r, center.dy), p);

    if (cog != null) {
      final dx = cog!.x.clamp(-0.5, 0.5) * r * 2;
      final dy = -cog!.y.clamp(-0.5, 0.5) * r * 2;
      final dot = Offset(center.dx + dx, center.dy + dy);

      // Trail line from center
      canvas.drawLine(center, dot, Paint()..color = Colors.cyanAccent.withOpacity(0.3)..strokeWidth = 1);
      canvas.drawCircle(dot, 7, Paint()..color = Colors.cyanAccent.withOpacity(0.9));
      canvas.drawCircle(dot, 7, Paint()..color = Colors.white38..style = PaintingStyle.stroke..strokeWidth = 1);
    }
  }

  @override
  bool shouldRepaint(_DialPainter old) => old.cog != cog;
}
