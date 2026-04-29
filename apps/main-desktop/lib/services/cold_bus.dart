import 'dart:convert';

/// Cold-path MQTT client helpers + constants.
///
/// The live MQTT connection (via mqtt_client) is managed by ColdBusClient,
/// which wraps this class. Static helpers here are unit-testable without a broker.
class ColdBus {
  // --- known service IDs ---
  static const _validSrcs = {
    'main-desktop',
    'doctor-mobile',
    'display-monitor',
    'vr-game',
    'pose-tracker',
    'mcu-bridge',
    'mock-cog',
    'mock-pose',
  };

  // Topics main-desktop may publish
  static const _publishTopics = {
    'session/state',
    'catalog/programs',
    'telemetry/cog',
    'telemetry/pose',
    'telemetry/orientation',
    'telemetry/health',
  };

  // Topics main-desktop may subscribe to (control from doctor)
  static const _subscribableTopics = {
    'control/session',
    'control/program',
    'control/calibrate',
    'control/estop',
  };

  // --- static helpers (unit-testable) ---

  static Map<String, dynamic> buildEnvelope({required String src}) {
    if (!_validSrcs.contains(src)) {
      throw ArgumentError('Unknown service src: $src');
    }
    return {
      'v': 1,
      'ts': DateTime.now().microsecondsSinceEpoch,
      'src': src,
    };
  }

  static String encodePayload(Map<String, dynamic> msg) => jsonEncode(msg);

  static Map<String, dynamic> decodePayload(String raw) =>
      jsonDecode(raw) as Map<String, dynamic>;

  static bool validPublishTopic(String topic) {
    if (_publishTopics.contains(topic)) return true;
    if (topic.startsWith('ack/')) return true;
    if (topic.startsWith('status/')) return true;
    return false;
  }

  static bool validSubscribeTopic(String topic) =>
      _subscribableTopics.contains(topic);

  static String ackTopic(String cmdId) => 'ack/$cmdId';

  static Map<String, dynamic> buildAck({
    required String cmdId,
    required bool ok,
    String? errorCode,
    String? message,
  }) {
    final env = buildEnvelope(src: 'main-desktop');
    return {
      ...env,
      'cmd_id': cmdId,
      'ok': ok,
      if (errorCode != null) 'error_code': errorCode,
      if (message != null) 'message': message,
    };
  }
}
