import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:main_desktop/services/cold_bus.dart';

// ColdBus wraps paho mqtt_client. Unit tests use the fake transport injected
// via constructor so we never need a live broker.

void main() {
  group('ColdBus message building', () {
    test('buildEnvelope includes v, ts, src', () {
      final env = ColdBus.buildEnvelope(src: 'main-desktop');
      expect(env['v'], 1);
      expect(env['ts'], isA<int>());
      expect(env['src'], 'main-desktop');
    });

    test('buildEnvelope ts is recent (within 1 second)', () {
      final before = DateTime.now().microsecondsSinceEpoch;
      final env = ColdBus.buildEnvelope(src: 'main-desktop');
      final after = DateTime.now().microsecondsSinceEpoch;
      expect(env['ts'], greaterThanOrEqualTo(before));
      expect(env['ts'], lessThanOrEqualTo(after));
    });

    test('buildEnvelope rejects unknown src', () {
      expect(() => ColdBus.buildEnvelope(src: 'rogue'), throwsArgumentError);
    });

    test('encodePayload produces valid JSON', () {
      final payload = ColdBus.encodePayload({'v': 1, 'ts': 0, 'src': 'main-desktop', 'state': 'idle'});
      final decoded = jsonDecode(payload);
      expect(decoded['state'], 'idle');
    });
  });

  group('ColdBus topic validation', () {
    test('validPublishTopic accepts known topics', () {
      expect(ColdBus.validPublishTopic('session/state'), isTrue);
      expect(ColdBus.validPublishTopic('telemetry/cog'), isTrue);
      expect(ColdBus.validPublishTopic('ack/some-uuid'), isTrue);
    });

    test('validPublishTopic rejects doctor-only topics', () {
      expect(ColdBus.validPublishTopic('control/session'), isFalse);
      expect(ColdBus.validPublishTopic('control/estop'), isFalse);
    });

    test('validSubscribeTopic accepts control topics for main-desktop', () {
      expect(ColdBus.validSubscribeTopic('control/session'), isTrue);
      expect(ColdBus.validSubscribeTopic('control/program'), isTrue);
      expect(ColdBus.validSubscribeTopic('control/estop'), isTrue);
    });
  });

  group('ColdBus ack helpers', () {
    test('ackTopic returns correct pattern', () {
      expect(ColdBus.ackTopic('abc-123'), 'ack/abc-123');
    });

    test('buildAck produces required fields', () {
      final ack = ColdBus.buildAck(cmdId: 'abc-123', ok: true);
      expect(ack['cmd_id'], 'abc-123');
      expect(ack['ok'], isTrue);
      expect(ack['v'], 1);
    });

    test('buildAck with error includes error_code', () {
      final ack = ColdBus.buildAck(cmdId: 'abc-123', ok: false, errorCode: 'E.session.invalid_transition');
      expect(ack['ok'], isFalse);
      expect(ack['error_code'], 'E.session.invalid_transition');
    });
  });
}
