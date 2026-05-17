import 'dart:async';
import 'dart:convert';
import 'dart:io';

/// Thin wrapper around [Process.start].
/// Merges stdout + stderr into a single broadcast [Stream<String>] of lines.
/// PYTHONUNBUFFERED=1 is always injected so Python print() arrives live.
class ProcessRunner {
  final String executable;
  final List<String> args;
  final Map<String, String> extraEnv;
  final String? workingDirectory;

  Process? _process;
  final _controller = StreamController<String>.broadcast();
  final _exitCompleter = Completer<int>();
  bool _running = false;
  int? _pid;

  ProcessRunner(
    this.executable,
    this.args, {
    this.extraEnv = const {},
    this.workingDirectory,
  });

  Stream<String> get lines => _controller.stream;
  bool get running => _running;
  Future<int> get exitCode => _exitCompleter.future;
  int? get pid => _pid;

  Future<void> start() async {
    final env = Map<String, String>.from(Platform.environment)
      ..addAll({'PYTHONUNBUFFERED': '1'})
      ..addAll(extraEnv);

    _process = await Process.start(
      executable,
      args,
      environment: env,
      workingDirectory: workingDirectory,
    );
    _pid = _process!.pid;
    _running = true;

    int pending = 2;

    void emit(String line) {
      if (!_controller.isClosed) _controller.add(line);
    }

    void streamDone() {
      pending--;
      if (pending == 0) {
        _process!.exitCode.then((code) {
          _running = false;
          if (!_exitCompleter.isCompleted) _exitCompleter.complete(code);
          if (!_controller.isClosed) _controller.close();
        });
      }
    }

    _process!.stdout
        .transform(utf8.decoder)
        .transform(const LineSplitter())
        .listen(emit, onDone: streamDone, onError: (_) => streamDone());

    _process!.stderr
        .transform(utf8.decoder)
        .transform(const LineSplitter())
        .listen(emit, onDone: streamDone, onError: (_) => streamDone());
  }

  void kill([ProcessSignal signal = ProcessSignal.sigint]) {
    // Windows doesn't support POSIX signals via Process.kill(); use default
    // TerminateProcess instead (mapped to Process.kill() with no arg).
    if (Platform.isWindows) {
      _process?.kill();
    } else {
      _process?.kill(signal);
    }
  }
}
