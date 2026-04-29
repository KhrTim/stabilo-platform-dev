import 'dart:convert';
import '../state/doctor_state.dart';

class ParsedCog {
  final double x;
  final double y;
  final double weightKg;
  const ParsedCog({required this.x, required this.y, required this.weightKg});
}

class ParsedSessionState {
  final String state;
  final String? sessionId;
  final String? programId;
  const ParsedSessionState({required this.state, this.sessionId, this.programId});
}

abstract class ColdBusParser {
  static ParsedCog? parseCog(String raw) {
    try {
      final m = jsonDecode(raw) as Map<String, dynamic>;
      if (!m.containsKey('x') || !m.containsKey('y') || !m.containsKey('weight_kg')) {
        return null;
      }
      return ParsedCog(
        x: (m['x'] as num).toDouble(),
        y: (m['y'] as num).toDouble(),
        weightKg: (m['weight_kg'] as num).toDouble(),
      );
    } catch (_) {
      return null;
    }
  }

  static ParsedSessionState? parseSessionState(String raw) {
    try {
      final m = jsonDecode(raw) as Map<String, dynamic>;
      if (!m.containsKey('state')) return null;
      return ParsedSessionState(
        state: m['state'] as String,
        sessionId: m['session_id'] as String?,
        programId: m['program_id'] as String?,
      );
    } catch (_) {
      return null;
    }
  }

  static String buildControlSession({
    required String action,
    required String cmdId,
    String? programId,
    String? reason,
  }) {
    final m = <String, dynamic>{
      'v': 1,
      'ts': DateTime.now().microsecondsSinceEpoch,
      'src': 'doctor-mobile',
      'action': action,
      'cmd_id': cmdId,
    };
    if (programId != null) m['program_id'] = programId;
    if (reason != null) m['reason'] = reason;
    return jsonEncode(m);
  }

  static DoctorCogData? cogDataFromParsed(ParsedCog parsed) {
    return DoctorCogData(x: parsed.x, y: parsed.y, weightKg: parsed.weightKg);
  }
}
