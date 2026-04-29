import 'package:flutter/foundation.dart';

enum SessionState {
  idle,
  setup,
  calibrate,
  ready,
  run,
  paused,
  end,
  fault,
  estop,
}

class TransitionRecord {
  final SessionState from;
  final SessionState to;
  final String? reason;
  final DateTime at;

  TransitionRecord({required this.from, required this.to, this.reason})
      : at = DateTime.now();
}

class SessionFsm extends ChangeNotifier {
  SessionState _state = SessionState.idle;
  String? _sessionId;
  String? _programId;
  final List<TransitionRecord> _log = [];

  SessionState get state => _state;
  String? get sessionId => _sessionId;
  String? get programId => _programId;
  List<TransitionRecord> get transitionLog => List.unmodifiable(_log);

  // --- transitions ---

  void selectProgram(String programId) {
    _require(SessionState.idle, 'selectProgram');
    _programId = programId;
    _sessionId = _generateId();
    _transition(SessionState.setup);
  }

  void setupComplete({required bool calibrationNeeded}) {
    _require(SessionState.setup, 'setupComplete');
    _transition(calibrationNeeded ? SessionState.calibrate : SessionState.ready);
  }

  void calibrationDone() {
    _require(SessionState.calibrate, 'calibrationDone');
    _transition(SessionState.ready);
  }

  void requestCalibration() {
    _require(SessionState.ready, 'requestCalibration');
    _transition(SessionState.calibrate);
  }

  void start() {
    _require(SessionState.ready, 'start');
    _transition(SessionState.run);
  }

  void pause() {
    _require(SessionState.run, 'pause');
    _transition(SessionState.paused);
  }

  void resume() {
    _require(SessionState.paused, 'resume');
    _transition(SessionState.run);
  }

  void stop() {
    if (_state != SessionState.run && _state != SessionState.paused) {
      throw StateError('stop requires run or paused, got $_state');
    }
    _transition(SessionState.end);
  }

  void ackEnd() {
    _require(SessionState.end, 'ackEnd');
    _programId = null;
    _sessionId = null;
    _transition(SessionState.idle);
  }

  void fault({required String reason}) {
    const allowed = {
      SessionState.setup,
      SessionState.calibrate,
      SessionState.ready,
      SessionState.run,
      SessionState.paused,
      SessionState.end,
    };
    if (!allowed.contains(_state)) {
      throw StateError('fault not allowed from $_state');
    }
    _transition(SessionState.fault, reason: reason);
  }

  void estop({required String reason}) {
    if (_state == SessionState.idle) {
      throw StateError('estop not allowed from idle');
    }
    _transition(SessionState.estop, reason: reason);
  }

  void reset() {
    if (_state != SessionState.fault && _state != SessionState.estop) {
      throw StateError('reset requires fault or estop, got $_state');
    }
    _programId = null;
    _sessionId = null;
    _transition(SessionState.idle);
  }

  // --- internals ---

  void _require(SessionState expected, String op) {
    if (_state != expected) {
      throw StateError('$op requires $_state == $expected');
    }
  }

  void _transition(SessionState next, {String? reason}) {
    _log.add(TransitionRecord(from: _state, to: next, reason: reason));
    _state = next;
    notifyListeners();
  }

  static String _generateId() {
    final now = DateTime.now().microsecondsSinceEpoch;
    return now.toRadixString(16).padLeft(16, '0');
  }
}
