import 'dart:io';
import 'package:path/path.dart' as p;

enum BinId { poseCalibrate, poseTracker, mcuBridge }

enum PyScriptId { zmqProxy, wsBridge, mockCog, mockState, mockPython, busPython }

/// Locates venv binaries by walking up from [Directory.current].
/// Results are cached for the session lifetime.
/// Handles macOS/Linux (.venv/bin/) and Windows (.venv/Scripts/*.exe).
class RepoPaths {
  static String? _repoRoot;
  static final Map<Object, String?> _cache = {};

  static String? get repoRoot {
    _repoRoot ??= _findRepoRoot();
    return _repoRoot;
  }

  /// Clears cached root (useful in tests).
  static void reset() {
    _repoRoot = null;
    _cache.clear();
  }

  static String _venvBin(String pkg, String name) {
    if (Platform.isWindows) {
      return '$pkg/.venv/Scripts/$name.exe';
    }
    return '$pkg/.venv/bin/$name';
  }

  static String _venvPython(String pkg) {
    if (Platform.isWindows) {
      return '$pkg/.venv/Scripts/python.exe';
    }
    return '$pkg/.venv/bin/python';
  }

  static Map<BinId, String> get _binRelPaths => {
        BinId.poseCalibrate: _venvBin('services/pose-tracker', 'pose-calibrate'),
        BinId.poseTracker: _venvBin('services/pose-tracker', 'pose-tracker'),
        BinId.mcuBridge: _venvBin('services/mcu-bridge', 'mcu-bridge'),
      };

  static Map<PyScriptId, String> get _pyRelPaths => {
        PyScriptId.zmqProxy: 'services/mocks/zmq_proxy.py',
        PyScriptId.wsBridge: 'services/zmq_ws_bridge.py',
        PyScriptId.mockCog: 'services/mocks/mock_cog.py',
        PyScriptId.mockState: 'services/mocks/mock_state.py',
        PyScriptId.mockPython: _venvPython('services/mocks'),
        PyScriptId.busPython: _venvPython('libs/stabilo-bus-py'),
      };

  static String? _findRepoRoot() {
    var dir = Directory.current;
    for (var i = 0; i < 8; i++) {
      final probe = Platform.isWindows
          ? p.join(dir.path, 'services', 'pose-tracker', '.venv', 'Scripts',
              'pose-calibrate.exe')
          : p.join(dir.path, 'services', 'pose-tracker', '.venv', 'bin',
              'pose-calibrate');
      if (File(probe).existsSync()) return dir.path;
      final parent = dir.parent;
      if (parent.path == dir.path) break;
      dir = parent;
    }
    return null;
  }

  static String? pathFor(BinId id) => _resolve(id, _binRelPaths[id]!);

  static String? scriptFor(PyScriptId id) => _resolve(id, _pyRelPaths[id]!);

  static String? _resolve(Object key, String rel) {
    if (_cache.containsKey(key)) return _cache[key];
    final root = repoRoot;
    if (root == null) {
      _cache[key] = null;
      return null;
    }
    final full = p.joinAll([root, ...rel.split('/')]);
    final result = File(full).existsSync() ? full : null;
    _cache[key] = result;
    return result;
  }

  static String join(String rel) {
    final root = repoRoot ?? '';
    return p.joinAll([root, ...rel.split('/')]);
  }

  static String mockCalibPath() =>
      join('services/pose-tracker/mock_calib.json');
}
