import 'dart:async';
import 'dart:io';
import 'package:flutter/foundation.dart';
import '../services/process_runner.dart';
import '../services/repo_paths.dart';

enum CalibStep { generateBoard, intrinsic0, intrinsic1, stereo, verify }

enum StepStatus { idle, running, ok, failed }

class VerifyResult {
  final Map<String, String> fields;
  final bool hashOk;
  const VerifyResult(this.fields, {required this.hashOk});
}

class CalibrationState extends ChangeNotifier {
  final Map<CalibStep, StepStatus> _status = {
    for (final s in CalibStep.values) s: StepStatus.idle,
  };
  final Map<CalibStep, String?> _rms = {};
  final Map<CalibStep, String?> _outputPath = {};
  final Map<CalibStep, List<String>> _logs = {
    for (final s in CalibStep.values) s: [],
  };

  CalibStep? _activeStep;
  ProcessRunner? _runner;
  StreamSubscription<String>? _logSub;
  VerifyResult? _verifyResult;
  int _runId = 0;

  static final _rmsRe = RegExp(r'RMS[=:\s]+([\d.]+)\s*px');

  StepStatus statusOf(CalibStep step) => _status[step]!;
  String? rmsOf(CalibStep step) => _rms[step];
  String? outputPathOf(CalibStep step) => _outputPath[step];
  List<String> logLinesOf(CalibStep step) => List.unmodifiable(_logs[step]!);
  CalibStep? get activeStep => _activeStep;
  bool get isRunning => _activeStep != null;
  VerifyResult? get verifyResult => _verifyResult;

  Future<void> generateBoard(String outPath) =>
      _run(CalibStep.generateBoard, ['generate-board', '--output', outPath, '--dpi', '150'], outPath);

  Future<void> runIntrinsic(CalibStep step, int camId, String outPath, double autoDelay) {
    assert(step == CalibStep.intrinsic0 || step == CalibStep.intrinsic1);
    final args = ['intrinsic', '--camera', '$camId', '--output', outPath];
    if (autoDelay > 0) args.addAll(['--auto-delay', autoDelay.toStringAsFixed(1)]);
    return _run(step, args, outPath);
  }

  Future<void> runStereo(
    String cam0Path,
    String cam1Path,
    String outPath,
    int cam0Id,
    int cam1Id,
    double autoDelay,
  ) {
    final args = [
      'stereo',
      '--cam0', cam0Path,
      '--cam1', cam1Path,
      '--cameras', '$cam0Id', '$cam1Id',
      '--output', outPath,
    ];
    if (autoDelay > 0) args.addAll(['--auto-delay', autoDelay.toStringAsFixed(1)]);
    return _run(CalibStep.stereo, args, outPath);
  }

  Future<void> runVerify(String calibPath) =>
      _run(CalibStep.verify, ['verify', '--calib', calibPath], null);

  void stopActive() => _runner?.kill(ProcessSignal.sigint);

  Future<void> _run(CalibStep step, List<String> args, String? expectedOutput) async {
    // Cancel any running step
    if (_runner?.running == true) {
      _runner!.kill();
      await _runner!.exitCode.timeout(
        const Duration(seconds: 2),
        onTimeout: () => -1,
      );
    }

    final bin = RepoPaths.pathFor(BinId.poseCalibrate);
    if (bin == null) {
      _status[step] = StepStatus.failed;
      _logs[step]!
        ..clear()
        ..add('ERROR: pose-calibrate not found. Run setup commands from runbook §8.2 first.');
      notifyListeners();
      return;
    }

    final myId = ++_runId;
    _activeStep = step;
    _status[step] = StepStatus.running;
    _logs[step] = [];
    _rms.remove(step);
    if (step == CalibStep.verify) _verifyResult = null;
    notifyListeners();

    final runner = ProcessRunner(bin, args, workingDirectory: RepoPaths.repoRoot);
    _runner = runner;

    await _logSub?.cancel();
    final logBuf = _logs[step]!;
    _logSub = runner.lines.listen((line) {
      logBuf.add(line);
      if (logBuf.length > 200) logBuf.removeAt(0);
      final m = _rmsRe.firstMatch(line);
      if (m != null) _rms[step] = '${m.group(1)} px';
      notifyListeners();
    });

    try {
      await runner.start();
    } catch (e) {
      if (myId != _runId) return;
      _status[step] = StepStatus.failed;
      logBuf.add('ERROR starting process: $e');
      _activeStep = null;
      notifyListeners();
      return;
    }

    final code = await runner.exitCode;
    if (myId != _runId) return; // superseded by a newer run

    if (step == CalibStep.verify) {
      _verifyResult = _parseVerify(logBuf);
    }

    final fileOk = expectedOutput == null || await File(expectedOutput).exists();
    _status[step] = (code == 0 && fileOk) ? StepStatus.ok : StepStatus.failed;
    _outputPath[step] = expectedOutput;
    _activeStep = null;
    notifyListeners();
  }

  static VerifyResult _parseVerify(List<String> lines) {
    final fields = <String, String>{};
    for (final line in lines) {
      final idx = line.indexOf(':');
      if (idx < 0) continue;
      final key = line.substring(0, idx).trim();
      final val = line.substring(idx + 1).trim();
      if (key.isNotEmpty && val.isNotEmpty) fields[key] = val;
    }
    final hashOk = fields['Hash']?.startsWith('OK') == true;
    return VerifyResult(fields, hashOk: hashOk);
  }

  @override
  void dispose() {
    _logSub?.cancel();
    _runner?.kill();
    super.dispose();
  }
}
