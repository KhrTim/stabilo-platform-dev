import 'package:flutter_test/flutter_test.dart';
import 'package:display_monitor/state/display_state.dart';

void main() {
  group('DisplayState', () {
    late DisplayState state;

    setUp(() => state = DisplayState());
    tearDown(() => state.dispose());

    test('initial CoG is null', () {
      expect(state.cog, isNull);
    });

    test('updateCog stores value and notifies', () {
      var notified = false;
      state.addListener(() => notified = true);
      state.updateCog(CogData(x: 0.1, y: -0.05, weightKg: 70.0));
      expect(notified, isTrue);
      expect(state.cog!.x, 0.1);
      expect(state.cog!.y, -0.05);
    });

    test('updateCog clamps x to [-0.5, 0.5]', () {
      state.updateCog(CogData(x: 0.9, y: 0.0, weightKg: 70.0));
      expect(state.cog!.x, 0.5);
      state.updateCog(CogData(x: -0.9, y: 0.0, weightKg: 70.0));
      expect(state.cog!.x, -0.5);
    });

    test('updateCog clamps y to [-0.5, 0.5]', () {
      state.updateCog(CogData(x: 0.0, y: 0.9, weightKg: 70.0));
      expect(state.cog!.y, 0.5);
    });

    test('initial skeleton is null', () {
      expect(state.skeleton, isNull);
    });

    test('updateSkeleton stores value and notifies', () {
      var notified = false;
      state.addListener(() => notified = true);
      final kps = List.generate(17, (i) => Keypoint(id: i, x: 0, y: 0, z: 0, conf: 0.9));
      state.updateSkeleton(SkeletonData(keypoints: kps, backend: 'yolo', calibHash: 'abc'));
      expect(notified, isTrue);
      expect(state.skeleton!.backend, 'yolo');
      expect(state.skeleton!.keypoints.length, 17);
    });

    test('clearSkeleton sets skeleton to null and notifies', () {
      state.updateSkeleton(SkeletonData(keypoints: [], backend: 'yolo', calibHash: ''));
      var notified = false;
      state.addListener(() => notified = true);
      state.clearSkeleton();
      expect(state.skeleton, isNull);
      expect(notified, isTrue);
    });

    test('updateSessionInfo stores and notifies', () {
      var notified = false;
      state.addListener(() => notified = true);
      state.updateSessionInfo(sessionId: 'abc123', sessionState: 'run', programId: 'balance_reach');
      expect(state.sessionId, 'abc123');
      expect(state.sessionState, 'run');
      expect(state.programId, 'balance_reach');
      expect(notified, isTrue);
    });

    test('staleness: cog older than 2s is stale', () {
      state.updateCog(CogData(x: 0.0, y: 0.0, weightKg: 70.0,
          timestamp: DateTime.now().subtract(const Duration(seconds: 3))));
      expect(state.isCogStale, isTrue);
    });

    test('staleness: fresh cog not stale', () {
      state.updateCog(CogData(x: 0.0, y: 0.0, weightKg: 70.0));
      expect(state.isCogStale, isFalse);
    });
  });
}
