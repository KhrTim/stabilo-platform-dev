import 'dart:async';
import 'dart:io';
import 'package:flutter/foundation.dart';
import '../services/process_runner.dart';
import '../services/repo_paths.dart';

enum ServiceId { zmqProxy, mockCog, mockState, mcuBridge, poseTracker, wsBridge }

enum ServiceStatus { idle, starting, running, stopped, failed }

class ServiceEntry {
  final ServiceId id;
  final String displayName;
  final String note;
  ServiceStatus status;
  ProcessRunner? runner;
  int? lastExitCode;
  final List<String> log;

  ServiceEntry({
    required this.id,
    required this.displayName,
    required this.note,
    this.status = ServiceStatus.idle,
  }) : log = [];
}

class ServicesState extends ChangeNotifier {
  late final List<ServiceEntry> services;
  bool _startingAll = false;

  bool get startingAll => _startingAll;

  ServicesState() {
    services = [
      ServiceEntry(id: ServiceId.zmqProxy,    displayName: 'ZMQ Proxy',     note: ':5550/5551, :5560/5561'),
      ServiceEntry(id: ServiceId.mockCog,     displayName: 'Mock CoG',      note: '60 Hz Lissajous'),
      ServiceEntry(id: ServiceId.mockState,   displayName: 'Mock State',    note: '1 Hz heartbeat'),
      ServiceEntry(id: ServiceId.mcuBridge,   displayName: 'MCU Bridge',    note: '--port mock'),
      ServiceEntry(id: ServiceId.poseTracker, displayName: 'Pose Tracker',  note: '--backend mock'),
      ServiceEntry(id: ServiceId.wsBridge,    displayName: 'WS Bridge',     note: 'ws://localhost:8765'),
    ];
  }

  ServiceEntry entryFor(ServiceId id) => services.firstWhere((s) => s.id == id);

  Future<void> start(ServiceId id) async {
    final entry = entryFor(id);
    if (entry.status == ServiceStatus.running || entry.status == ServiceStatus.starting) return;

    final inv = _buildInvocation(id);
    if (inv == null) {
      entry.status = ServiceStatus.failed;
      entry.log
        ..clear()
        ..add('ERROR: Could not locate executable. Ensure venvs are set up (runbook §8.2).');
      notifyListeners();
      return;
    }

    entry.status = ServiceStatus.starting;
    entry.log.clear();
    entry.lastExitCode = null;
    notifyListeners();

    final runner = ProcessRunner(
      inv.executable,
      inv.args,
      workingDirectory: RepoPaths.repoRoot,
    );
    entry.runner = runner;

    runner.lines.listen(
      (line) {
        entry.log.add(line);
        if (entry.log.length > 200) entry.log.removeAt(0);
        // Transition starting -> running on ready-line match
        if (entry.status == ServiceStatus.starting && inv.readyPattern != null) {
          if (line.contains(inv.readyPattern!)) {
            entry.status = ServiceStatus.running;
          }
        }
        notifyListeners();
      },
      onDone: () {
        if (entry.status != ServiceStatus.stopped) {
          entry.status = ServiceStatus.stopped;
          notifyListeners();
        }
      },
    );

    try {
      await runner.start();
      // Services with no ready-line are considered running immediately
      if (inv.readyPattern == null && entry.status == ServiceStatus.starting) {
        entry.status = ServiceStatus.running;
        notifyListeners();
      }
      runner.exitCode.then((code) {
        entry.lastExitCode = code;
        if (entry.status != ServiceStatus.stopped) {
          entry.status = code == 0 ? ServiceStatus.stopped : ServiceStatus.failed;
          notifyListeners();
        }
      });
    } catch (e) {
      entry.status = ServiceStatus.failed;
      entry.log.add('ERROR: $e');
      notifyListeners();
    }
  }

  void stop(ServiceId id) {
    final entry = entryFor(id);
    if (entry.runner?.running == true) {
      entry.runner!.kill(ProcessSignal.sigint);
      entry.status = ServiceStatus.stopped;
      notifyListeners();
    }
  }

  Future<void> startAll() async {
    _startingAll = true;
    notifyListeners();
    try {
      // 1. ZMQ proxy first
      await start(ServiceId.zmqProxy);
      await Future.delayed(const Duration(milliseconds: 600));

      // 2. Mock publishers in parallel
      await Future.wait([
        start(ServiceId.mockCog),
        start(ServiceId.mockState),
      ]);

      // 3. MCU bridge — wait for ready
      await start(ServiceId.mcuBridge);
      await _waitForRunning(ServiceId.mcuBridge, const Duration(seconds: 4));

      // 4. Pose tracker — wait for ready (model warmup takes time)
      await start(ServiceId.poseTracker);
      await _waitForRunning(ServiceId.poseTracker, const Duration(seconds: 8));

      await Future.delayed(const Duration(seconds: 1));

      // 5. WS bridge last
      await start(ServiceId.wsBridge);
      await _waitForRunning(ServiceId.wsBridge, const Duration(seconds: 3));
    } finally {
      _startingAll = false;
      notifyListeners();
    }
  }

  void stopAll() {
    for (final entry in services.reversed) {
      if (entry.runner?.running == true) {
        entry.runner!.kill(ProcessSignal.sigint);
        entry.status = ServiceStatus.stopped;
      }
    }
    notifyListeners();
  }

  Future<void> _waitForRunning(ServiceId id, Duration timeout) async {
    final entry = entryFor(id);
    final deadline = DateTime.now().add(timeout);
    while (entry.status == ServiceStatus.starting && DateTime.now().isBefore(deadline)) {
      await Future.delayed(const Duration(milliseconds: 100));
    }
  }

  _Invocation? _buildInvocation(ServiceId id) {
    switch (id) {
      case ServiceId.zmqProxy:
        final py = RepoPaths.scriptFor(PyScriptId.busPython);
        final sc = RepoPaths.scriptFor(PyScriptId.zmqProxy);
        if (py == null || sc == null) return null;
        return _Invocation(py, [sc], null);

      case ServiceId.mockCog:
        final py = RepoPaths.scriptFor(PyScriptId.mockPython);
        final sc = RepoPaths.scriptFor(PyScriptId.mockCog);
        if (py == null || sc == null) return null;
        return _Invocation(py, [sc], null);

      case ServiceId.mockState:
        final py = RepoPaths.scriptFor(PyScriptId.mockPython);
        final sc = RepoPaths.scriptFor(PyScriptId.mockState);
        if (py == null || sc == null) return null;
        return _Invocation(py, [sc], null);

      case ServiceId.mcuBridge:
        final bin = RepoPaths.pathFor(BinId.mcuBridge);
        if (bin == null) return null;
        return _Invocation(bin, ['--port', 'mock'], 'mcu-bridge running on');

      case ServiceId.poseTracker:
        final bin = RepoPaths.pathFor(BinId.poseTracker);
        if (bin == null) return null;
        return _Invocation(bin, [
          '--calib', RepoPaths.mockCalibPath(),
          '--cameras', 'mock',
          '--backend', 'mock',
        ], 'Pose tracker running');

      case ServiceId.wsBridge:
        final py = RepoPaths.scriptFor(PyScriptId.busPython);
        final sc = RepoPaths.scriptFor(PyScriptId.wsBridge);
        if (py == null || sc == null) return null;
        return _Invocation(py, [sc], 'ZMQ subscriber connected');
    }
  }

  @override
  void dispose() {
    stopAll();
    super.dispose();
  }
}

class _Invocation {
  final String executable;
  final List<String> args;
  final String? readyPattern;
  const _Invocation(this.executable, this.args, this.readyPattern);
}
