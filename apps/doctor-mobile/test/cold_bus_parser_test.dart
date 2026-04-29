import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:doctor_mobile/services/cold_bus_parser.dart';

void main() {
  group('ColdBusParser.parseCog', () {
    test('parses valid telemetry/cog message', () {
      final json = jsonEncode({
        'v': 1,
        'ts': 1000000,
        'src': 'main-desktop',
        'x': 0.05,
        'y': -0.02,
        'weight_kg': 68.5,
      });
      final cog = ColdBusParser.parseCog(json);
      expect(cog, isNotNull);
      expect(cog!.x, 0.05);
      expect(cog.y, -0.02);
      expect(cog.weightKg, 68.5);
    });

    test('returns null on malformed JSON', () {
      expect(ColdBusParser.parseCog('not json'), isNull);
    });

    test('returns null when required fields missing', () {
      final json = jsonEncode({'v': 1, 'ts': 1000000, 'src': 'main-desktop'});
      expect(ColdBusParser.parseCog(json), isNull);
    });
  });

  group('ColdBusParser.parseSessionState', () {
    test('parses valid session/state message', () {
      final json = jsonEncode({
        'v': 1,
        'ts': 2000000,
        'src': 'main-desktop',
        'state': 'run',
        'session_id': 'abc-123',
        'program_id': 'balance_reach',
      });
      final s = ColdBusParser.parseSessionState(json);
      expect(s, isNotNull);
      expect(s!.state, 'run');
      expect(s.sessionId, 'abc-123');
      expect(s.programId, 'balance_reach');
    });

    test('returns null on missing state field', () {
      final json = jsonEncode({'v': 1, 'ts': 0, 'src': 'main-desktop'});
      expect(ColdBusParser.parseSessionState(json), isNull);
    });
  });

  group('ColdBusParser.buildControlSession', () {
    test('builds start command JSON', () {
      final payload = ColdBusParser.buildControlSession(
          action: 'start', programId: 'balance_reach', cmdId: 'cmd-1');
      final m = jsonDecode(payload) as Map<String, dynamic>;
      expect(m['action'], 'start');
      expect(m['program_id'], 'balance_reach');
      expect(m['cmd_id'], 'cmd-1');
      expect(m['src'], 'doctor-mobile');
      expect(m['v'], 1);
    });

    test('builds stop command without program_id', () {
      final payload = ColdBusParser.buildControlSession(
          action: 'stop', cmdId: 'cmd-2');
      final m = jsonDecode(payload) as Map<String, dynamic>;
      expect(m['action'], 'stop');
      expect(m.containsKey('program_id'), isFalse);
    });

    test('builds estop command', () {
      final payload = ColdBusParser.buildControlSession(
          action: 'estop', cmdId: 'cmd-3', reason: 'patient fell');
      final m = jsonDecode(payload) as Map<String, dynamic>;
      expect(m['action'], 'estop');
      expect(m['reason'], 'patient fell');
    });
  });
}
