import 'dart:io';
import 'package:path/path.dart' as p;

enum BinId { poseCalibrate, poseTracker, mcuBridge }

enum PyScriptId { zmqProxy, wsBridge, mockCog, mockState, mockPython, busPython }

/// Locates venv binaries by walking up from [Directory.current].
/// Results are cached for the session lifetime.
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

  static String? _findRepoRoot() {
    var dir = Directory.current;
    for (var i = 0; i < 8; i++) {
      final probe = p.join(
          dir.path, 'services', 'pose-tracker', '.venv', 'bin', 'pose-calibrate');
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

  static const _binRelPaths = {
    BinId.poseCalibrate: 'services/pose-tracker/.venv/bin/pose-calibrate',
    BinId.poseTracker: 'services/pose-tracker/.venv/bin/pose-tracker',
    BinId.mcuBridge: 'services/mcu-bridge/.venv/bin/mcu-bridge',
  };

  static const _pyRelPaths = {
    PyScriptId.zmqProxy: 'services/mocks/zmq_proxy.py',
    PyScriptId.wsBridge: 'services/zmq_ws_bridge.py',
    PyScriptId.mockCog: 'services/mocks/mock_cog.py',
    PyScriptId.mockState: 'services/mocks/mock_state.py',
    PyScriptId.mockPython: 'services/mocks/.venv/bin/python',
    PyScriptId.busPython: 'libs/stabilo-bus-py/.venv/bin/python',
  };

  static String join(String rel) {
    final root = repoRoot ?? '';
    return p.joinAll([root, ...rel.split('/')]);
  }

  static String mockCalibPath() =>
      join('services/pose-tracker/mock_calib.json');
}
