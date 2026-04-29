import 'package:flutter/foundation.dart';

class CogData {
  final double x;
  final double y;
  final double weightKg;
  final DateTime timestamp;

  CogData({
    required double x,
    required double y,
    required this.weightKg,
    DateTime? timestamp,
  })  : x = x.clamp(-0.5, 0.5),
        y = y.clamp(-0.5, 0.5),
        timestamp = timestamp ?? DateTime.now();
}

class Keypoint {
  final int id;
  final double x;
  final double y;
  final double z;
  final double conf;
  const Keypoint({required this.id, required this.x, required this.y, required this.z, required this.conf});
}

class SkeletonData {
  final List<Keypoint> keypoints;
  final String backend;
  final String calibHash;
  const SkeletonData({required this.keypoints, required this.backend, required this.calibHash});
}

class DisplayState extends ChangeNotifier {
  CogData? _cog;
  SkeletonData? _skeleton;
  String? _sessionId;
  String? _sessionState;
  String? _programId;

  CogData? get cog => _cog;
  SkeletonData? get skeleton => _skeleton;
  String? get sessionId => _sessionId;
  String? get sessionState => _sessionState;
  String? get programId => _programId;

  bool get isCogStale {
    if (_cog == null) return false;
    return DateTime.now().difference(_cog!.timestamp) > const Duration(seconds: 2);
  }

  void updateCog(CogData data) {
    _cog = data;
    notifyListeners();
  }

  void updateSkeleton(SkeletonData data) {
    _skeleton = data;
    notifyListeners();
  }

  void clearSkeleton() {
    _skeleton = null;
    notifyListeners();
  }

  void updateSessionInfo({
    required String sessionId,
    required String sessionState,
    required String programId,
  }) {
    _sessionId = sessionId;
    _sessionState = sessionState;
    _programId = programId;
    notifyListeners();
  }
}
