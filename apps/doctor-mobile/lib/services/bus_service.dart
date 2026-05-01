import 'dart:async';
import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:web_socket_channel/web_socket_channel.dart';
import '../state/doctor_state.dart';

class BusService {
  final DoctorState state;
  WebSocketChannel? _channel;
  Timer? _reconnectTimer;
  bool _disposed = false;

  static const _wsUri = 'ws://localhost:8765';
  static const _reconnectDelay = Duration(seconds: 2);

  BusService(this.state) {
    state.setConnectionStatus(ConnectionStatus.connecting);
    _connect();
  }

  void _connect() {
    if (_disposed) return;
    try {
      _channel = WebSocketChannel.connect(Uri.parse(_wsUri));
      state.setConnectionStatus(ConnectionStatus.connecting);
      _channel!.stream.listen(
        _onMessage,
        onError: (_) {
          state.setConnectionStatus(ConnectionStatus.error);
          _scheduleReconnect();
        },
        onDone: () {
          state.setConnectionStatus(ConnectionStatus.disconnected);
          _scheduleReconnect();
        },
      );
      state.setConnectionStatus(ConnectionStatus.connected);
      debugPrint('[BusService] connected to $_wsUri');
    } catch (_) {
      state.setConnectionStatus(ConnectionStatus.error);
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
      final msg   = jsonDecode(raw as String) as Map<String, dynamic>;
      final topic = msg['topic'] as String;
      final data  = msg['data']  as Map<String, dynamic>;

      switch (topic) {
        case 'cog':
          state.updateCog(DoctorCogData(
            x:        (data['x']         as num).toDouble(),
            y:        (data['y']         as num).toDouble(),
            weightKg: (data['weight_kg'] as num).toDouble(),
          ));
        case 'session':
          state.updateSessionState(
            data['state'] as String? ?? 'idle',
            sessionId:  data['session_id'] as String?,
            programId:  data['program_id'] as String?,
          );
      }
    } catch (e) {
      debugPrint('[BusService] parse error: $e');
    }
  }

  void sendCommand(Map<String, dynamic> cmd) {
    _channel?.sink.add(jsonEncode({'topic': 'session_cmd', 'data': cmd}));
  }

  void dispose() {
    _disposed = true;
    _reconnectTimer?.cancel();
    _channel?.sink.close();
  }
}
