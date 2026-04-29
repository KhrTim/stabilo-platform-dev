import 'package:flutter_test/flutter_test.dart';
import 'package:main_desktop/state/session_fsm.dart';

void main() {
  group('SessionFsm initial state', () {
    test('starts in idle', () {
      final fsm = SessionFsm();
      expect(fsm.state, SessionState.idle);
    });

    test('sessionId is null before any session', () {
      expect(SessionFsm().sessionId, isNull);
    });

    test('programId is null before selection', () {
      expect(SessionFsm().programId, isNull);
    });
  });

  group('idle → setup', () {
    test('selectProgram transitions idle → setup', () {
      final fsm = SessionFsm();
      fsm.selectProgram('balance_reach');
      expect(fsm.state, SessionState.setup);
      expect(fsm.programId, 'balance_reach');
    });

    test('sessionId generated on selectProgram', () {
      final fsm = SessionFsm();
      fsm.selectProgram('balance_reach');
      expect(fsm.sessionId, isNotNull);
      expect(fsm.sessionId!.length, greaterThan(0));
    });

    test('selectProgram rejected when not idle', () {
      final fsm = SessionFsm();
      fsm.selectProgram('p1');
      expect(() => fsm.selectProgram('p2'), throwsStateError);
    });
  });

  group('setup → calibrate / ready', () {
    test('setupComplete with no calibration needed → ready', () {
      final fsm = SessionFsm();
      fsm.selectProgram('p');
      fsm.setupComplete(calibrationNeeded: false);
      expect(fsm.state, SessionState.ready);
    });

    test('setupComplete with calibration needed → calibrate', () {
      final fsm = SessionFsm();
      fsm.selectProgram('p');
      fsm.setupComplete(calibrationNeeded: true);
      expect(fsm.state, SessionState.calibrate);
    });

    test('setupComplete rejected outside setup', () {
      final fsm = SessionFsm();
      expect(() => fsm.setupComplete(calibrationNeeded: false), throwsStateError);
    });
  });

  group('calibrate → ready', () {
    test('calibrationDone → ready', () {
      final fsm = SessionFsm()
        ..selectProgram('p')
        ..setupComplete(calibrationNeeded: true);
      fsm.calibrationDone();
      expect(fsm.state, SessionState.ready);
    });

    test('requestCalibration from ready → calibrate', () {
      final fsm = SessionFsm()
        ..selectProgram('p')
        ..setupComplete(calibrationNeeded: false);
      expect(fsm.state, SessionState.ready);
      fsm.requestCalibration();
      expect(fsm.state, SessionState.calibrate);
    });
  });

  group('ready → run', () {
    test('start from ready → run', () {
      final fsm = SessionFsm()
        ..selectProgram('p')
        ..setupComplete(calibrationNeeded: false);
      fsm.start();
      expect(fsm.state, SessionState.run);
    });

    test('start rejected outside ready', () {
      final fsm = SessionFsm();
      expect(() => fsm.start(), throwsStateError);
    });
  });

  group('run ↔ paused', () {
    SessionFsm runningFsm() => SessionFsm()
      ..selectProgram('p')
      ..setupComplete(calibrationNeeded: false)
      ..start();

    test('pause from run → paused', () {
      final fsm = runningFsm();
      fsm.pause();
      expect(fsm.state, SessionState.paused);
    });

    test('resume from paused → run', () {
      final fsm = runningFsm()..pause();
      fsm.resume();
      expect(fsm.state, SessionState.run);
    });

    test('pause rejected outside run', () {
      final fsm = SessionFsm();
      expect(() => fsm.pause(), throwsStateError);
    });
  });

  group('end', () {
    test('stop from run → end', () {
      final fsm = SessionFsm()
        ..selectProgram('p')
        ..setupComplete(calibrationNeeded: false)
        ..start();
      fsm.stop();
      expect(fsm.state, SessionState.end);
    });

    test('stop from paused → end', () {
      final fsm = SessionFsm()
        ..selectProgram('p')
        ..setupComplete(calibrationNeeded: false)
        ..start()
        ..pause();
      fsm.stop();
      expect(fsm.state, SessionState.end);
    });

    test('ackEnd from end → idle, clears program and sessionId', () {
      final fsm = SessionFsm()
        ..selectProgram('p')
        ..setupComplete(calibrationNeeded: false)
        ..start()
        ..stop();
      fsm.ackEnd();
      expect(fsm.state, SessionState.idle);
      expect(fsm.programId, isNull);
      expect(fsm.sessionId, isNull);
    });
  });

  group('fault', () {
    test('fault from any active state → fault', () {
      for (final state in [SessionState.setup, SessionState.ready, SessionState.run, SessionState.paused]) {
        final fsm = _fsmInState(state);
        fsm.fault(reason: 'E.cam.disconnect');
        expect(fsm.state, SessionState.fault, reason: 'from $state');
      }
    });

    test('fault rejected from idle', () {
      expect(() => SessionFsm().fault(reason: 'x'), throwsStateError);
    });

    test('reset from fault → idle', () {
      final fsm = SessionFsm()
        ..selectProgram('p')
        ..setupComplete(calibrationNeeded: false)
        ..fault(reason: 'E.cam.disconnect');
      fsm.reset();
      expect(fsm.state, SessionState.idle);
    });
  });

  group('estop', () {
    test('estop from run → estop', () {
      final fsm = SessionFsm()
        ..selectProgram('p')
        ..setupComplete(calibrationNeeded: false)
        ..start();
      fsm.estop(reason: 'doctor_button');
      expect(fsm.state, SessionState.estop);
    });

    test('reset from estop → idle', () {
      final fsm = SessionFsm()
        ..selectProgram('p')
        ..setupComplete(calibrationNeeded: false)
        ..start()
        ..estop(reason: 'hw');
      fsm.reset();
      expect(fsm.state, SessionState.idle);
    });
  });

  group('notifications', () {
    test('listeners notified on transition', () {
      final fsm = SessionFsm();
      int callCount = 0;
      fsm.addListener(() => callCount++);
      fsm.selectProgram('p');
      expect(callCount, 1);
    });

    test('transitionLog records history', () {
      final fsm = SessionFsm()
        ..selectProgram('p')
        ..setupComplete(calibrationNeeded: false)
        ..start();
      expect(fsm.transitionLog.length, 3);
      expect(fsm.transitionLog.last.to, SessionState.run);
    });
  });
}

/// Helper: build FSM already in the requested state for fault tests.
SessionFsm _fsmInState(SessionState target) {
  final fsm = SessionFsm()..selectProgram('p');
  switch (target) {
    case SessionState.setup:
      return fsm;
    case SessionState.calibrate:
      return fsm..setupComplete(calibrationNeeded: true);
    case SessionState.ready:
      return fsm..setupComplete(calibrationNeeded: false);
    case SessionState.run:
      return fsm..setupComplete(calibrationNeeded: false)..start();
    case SessionState.paused:
      return fsm..setupComplete(calibrationNeeded: false)..start()..pause();
    default:
      throw ArgumentError('No helper for $target');
  }
}
