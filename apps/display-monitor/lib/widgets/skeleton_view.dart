import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/display_state.dart';

// COCO-17 keypoint connections for skeleton rendering
const _bones = [
  [0, 1], [0, 2], [1, 3], [2, 4],          // head
  [5, 6],                                    // shoulders
  [5, 7], [7, 9], [6, 8], [8, 10],          // arms
  [5, 11], [6, 12],                          // torso sides
  [11, 12],                                  // hips
  [11, 13], [13, 15], [12, 14], [14, 16],   // legs
];

class SkeletonView extends StatelessWidget {
  const SkeletonView({super.key});

  @override
  Widget build(BuildContext context) {
    final skeleton = context.watch<DisplayState>().skeleton;
    if (skeleton == null) return const SizedBox.expand();
    return CustomPaint(
      painter: _SkeletonPainter(skeleton: skeleton),
      child: const SizedBox.expand(),
    );
  }
}

class _SkeletonPainter extends CustomPainter {
  final SkeletonData skeleton;
  const _SkeletonPainter({required this.skeleton});

  @override
  void paint(Canvas canvas, Size size) {
    final kpMap = {for (final kp in skeleton.keypoints) kp.id: kp};

    final bonePaint = Paint()
      ..color = Colors.greenAccent.withOpacity(0.7)
      ..strokeWidth = 1.5
      ..style = PaintingStyle.stroke;

    for (final bone in _bones) {
      final a = kpMap[bone[0]];
      final b = kpMap[bone[1]];
      if (a == null || b == null) continue;
      if (a.conf < 0.3 || b.conf < 0.3) continue;
      canvas.drawLine(_kpToCanvas(a, size), _kpToCanvas(b, size), bonePaint);
    }

    for (final kp in skeleton.keypoints) {
      if (kp.conf < 0.3) continue;
      canvas.drawCircle(
          _kpToCanvas(kp, size),
          3,
          Paint()
            ..color = Colors.greenAccent.withOpacity(kp.conf)
            ..style = PaintingStyle.fill);
    }
  }

  Offset _kpToCanvas(Keypoint kp, Size size) {
    // kp.x and kp.y are normalized [0,1] image coordinates
    return Offset(kp.x * size.width, kp.y * size.height);
  }

  @override
  bool shouldRepaint(_SkeletonPainter old) => old.skeleton != skeleton;
}
