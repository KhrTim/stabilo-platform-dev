import 'package:flutter_test/flutter_test.dart';
import 'package:doctor_mobile/state/doctor_state.dart';

void main() {
  group('DoctorState', () {
    late DoctorState state;
    setUp(() => state = DoctorState());
    tearDown(() => state.dispose());

    test('initial program selection is null', () {
      expect(state.selectedProgramId, isNull);
    });

    test('selectProgram stores id and notifies', () {
      var notified = false;
      state.addListener(() => notified = true);
      state.selectProgram('balance_reach');
      expect(state.selectedProgramId, 'balance_reach');
      expect(notified, isTrue);
    });

    test('selectProgram replaces previous selection', () {
      state.selectProgram('balance_reach');
      state.selectProgram('lateral_sway');
      expect(state.selectedProgramId, 'lateral_sway');
    });

    test('initial session state is idle', () {
      expect(state.sessionState, 'idle');
    });

    test('updateSessionState stores and notifies', () {
      var notified = false;
      state.addListener(() => notified = true);
      state.updateSessionState('run', sessionId: 'abc-123', programId: 'balance_reach');
      expect(state.sessionState, 'run');
      expect(state.sessionId, 'abc-123');
      expect(state.programId, 'balance_reach');
      expect(notified, isTrue);
    });

    test('initial CoG is null', () {
      expect(state.cog, isNull);
    });

    test('updateCog stores and notifies', () {
      var notified = false;
      state.addListener(() => notified = true);
      state.updateCog(DoctorCogData(x: 0.05, y: -0.02, weightKg: 71.0));
      expect(state.cog!.x, 0.05);
      expect(notified, isTrue);
    });

    test('canStart: only when session idle and program selected', () {
      expect(state.canStart, isFalse);
      state.selectProgram('balance_reach');
      expect(state.canStart, isTrue);
      state.updateSessionState('run', sessionId: 'x', programId: 'balance_reach');
      expect(state.canStart, isFalse);
    });

    test('canStop: only when session run or paused', () {
      expect(state.canStop, isFalse);
      state.updateSessionState('run', sessionId: 'x', programId: 'p');
      expect(state.canStop, isTrue);
      state.updateSessionState('paused', sessionId: 'x', programId: 'p');
      expect(state.canStop, isTrue);
      state.updateSessionState('idle', sessionId: null, programId: null);
      expect(state.canStop, isFalse);
    });

    test('canPause: only when running', () {
      expect(state.canPause, isFalse);
      state.updateSessionState('run', sessionId: 'x', programId: 'p');
      expect(state.canPause, isTrue);
      state.updateSessionState('paused', sessionId: 'x', programId: 'p');
      expect(state.canPause, isFalse);
    });

    test('connectionStatus defaults to disconnected', () {
      expect(state.connectionStatus, ConnectionStatus.disconnected);
    });

    test('setConnectionStatus notifies', () {
      var notified = false;
      state.addListener(() => notified = true);
      state.setConnectionStatus(ConnectionStatus.connected);
      expect(state.connectionStatus, ConnectionStatus.connected);
      expect(notified, isTrue);
    });
  });
}
