import 'dart:async';
import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:web_socket_channel/web_socket_channel.dart';
import '../state/display_state.dart';

class BusService {
  final DisplayState state;
  WebSocketChannel? _channel;
  Timer? _reconnectTimer;
  bool _disposed = false;

  static const _wsUri = 'ws://localhost:8765';
  static const _reconnectDelay = Duration(seconds: 2);

  BusService(this.state) {
    _connect();
  }

  void _connect() {
    if (_disposed) return;
    try {
      _channel = WebSocketChannel.connect(Uri.parse(_wsUri));
      _channel!.stream.listen(
        _onMessage,
        onError: (_) => _scheduleReconnect(),
        onDone: _scheduleReconnect,
      );
      debugPrint('[BusService] connected to $_wsUri');
    } catch (_) {
      _scheduleReconnect();
    }
  }

  void _scheduleReconnect() {
    if (_disposed) return;
    _channel = null;
    _reconnectTimer?.cancel();
    _reconnectTimer = Timer(_reconnectDelay, _connect);
  }

  void _onMessage(dynamic raw) {
    try {
      final msg = jsonDecode(raw as String) as Map<String, dynamic>;
      final topic = msg['topic'] as String;
      final data  = msg['data']  as Map<String, dynamic>;

      switch (topic) {
        case 'cog':
          state.updateCog(CogData(
            x:        (data['x']         as num).toDouble(),
            y:        (data['y']         as num).toDouble(),
            weightKg: (data['weight_kg'] as num).toDouble(),
          ));

        case 'pose':
          final rawKps = data['kps'] as List<dynamic>;
          final kps = rawKps.map((row) {
            final r = row as List<dynamic>;
            // Triangulated coords are in camera-frame mm:
            //   x: lateral mm, range ≈ ±250 mm
            //   y: (height − camera_height) mm, +618 = nose, −1052 = ankle
            //   z: depth mm (negative, not used for 2D display)
            final xMm = (r[1] as num).toDouble();
            final yMm = (r[2] as num).toDouble();
            return Keypoint(
              id:   (r[0] as num).toInt(),
              x:    (xMm / 250.0 * 0.4 + 0.5).clamp(0.0, 1.0),
              y:    ((618.0 - yMm) / 1670.0 * 0.9 + 0.05).clamp(0.0, 1.0),
              z:    (r[3] as num).toDouble(),
              conf: (r[4] as num).toDouble(),
            );
          }).toList();
          state.updateSkeleton(SkeletonData(
            keypoints: kps,
            backend:   data['backend']   as String? ?? '',
            calibHash: data['calib_hash'] as String? ?? '',
          ));

        case 'session':
          state.updateSessionInfo(
            sessionId:    data['session_id'] as String? ?? '',
            sessionState: data['state']      as String? ?? 'idle',
            programId:    data['program_id'] as String? ?? '',
          );
      }
    } catch (e) {
      debugPrint('[BusService] parse error: $e');
    }
  }

  void dispose() {
    _disposed = true;
    _reconnectTimer?.cancel();
    _channel?.sink.close();
  }
}
