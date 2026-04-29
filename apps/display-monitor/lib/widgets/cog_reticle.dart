import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/display_state.dart';

class CogReticle extends StatelessWidget {
  const CogReticle({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<DisplayState>();
    final cog = state.cog;
    final stale = state.isCogStale;

    return Stack(
      children: [
        CustomPaint(
          painter: _CogPainter(cog: cog, stale: stale),
          child: const SizedBox.expand(),
        ),
        if (cog != null)
          Positioned(
            bottom: 8,
            left: 0,
            right: 0,
            child: Center(
              child: Text(
                '${cog.weightKg.toStringAsFixed(1)} kg'
                '  x:${cog.x.toStringAsFixed(3)}'
                '  y:${cog.y.toStringAsFixed(3)}',
                style: const TextStyle(
                    color: Colors.white70, fontSize: 11, fontFamily: 'monospace'),
              ),
            ),
          ),
        if (stale)
          const Positioned(
            top: 8,
            left: 0,
            right: 0,
            child: Center(
              child: Text(
                'STALE',
                style: TextStyle(
                    color: Colors.orangeAccent,
                    fontWeight: FontWeight.bold,
                    fontSize: 13),
              ),
            ),
          ),
      ],
    );
  }
}

class _CogPainter extends CustomPainter {
  final CogData? cog;
  final bool stale;

  const _CogPainter({required this.cog, required this.stale});

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = size.shortestSide / 2 - 8;

    // Outer circle (safe zone boundary)
    canvas.drawCircle(
        center,
        radius,
        Paint()
          ..color = Colors.white12
          ..style = PaintingStyle.stroke
          ..strokeWidth = 1);

    // Cross hairs
    final hairPaint = Paint()
      ..color = Colors.white24
      ..strokeWidth = 0.5;
    canvas.drawLine(
        Offset(center.dx, center.dy - radius),
        Offset(center.dx, center.dy + radius),
        hairPaint);
    canvas.drawLine(
        Offset(center.dx - radius, center.dy),
        Offset(center.dx + radius, center.dy),
        hairPaint);

    // Rings at 25% and 50%
    for (final frac in [0.25, 0.5, 0.75]) {
      canvas.drawCircle(
          center,
          radius * frac * 2,
          Paint()
            ..color = Colors.white10
            ..style = PaintingStyle.stroke
            ..strokeWidth = 0.5);
    }

    if (cog != null) {
      final pos = CogPainterHelper.cogToCanvas(cog!.x, cog!.y, size);
      canvas.drawCircle(
          pos,
          8,
          Paint()
            ..color = stale
                ? Colors.orange.withOpacity(0.6)
                : Colors.cyanAccent.withOpacity(0.85)
            ..style = PaintingStyle.fill);
      canvas.drawCircle(
          pos,
          8,
          Paint()
            ..color = Colors.white38
            ..style = PaintingStyle.stroke
            ..strokeWidth = 1);
    } else {
      // Center dot when no data
      canvas.drawCircle(
          center,
          4,
          Paint()..color = Colors.white24..style = PaintingStyle.fill);
    }
  }

  @override
  bool shouldRepaint(_CogPainter old) => old.cog != cog || old.stale != stale;
}

abstract class CogPainterHelper {
  /// Maps CoG coordinates (meters, [-0.5,0.5]) to canvas pixels.
  /// x positive = right; y positive = up (inverted on canvas).
  static Offset cogToCanvas(double x, double y, Size size) {
    final cx = size.width / 2 + x * size.width;
    final cy = size.height / 2 - y * size.height;
    return Offset(cx, cy);
  }
}
