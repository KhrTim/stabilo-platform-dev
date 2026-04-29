import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:display_monitor/state/display_state.dart';
import 'package:display_monitor/widgets/cog_reticle.dart';

void main() {
  group('CogReticle widget', () {
    Widget buildUnderTest(DisplayState state) {
      return ChangeNotifierProvider<DisplayState>.value(
        value: state,
        child: const MaterialApp(
          home: Scaffold(body: CogReticle()),
        ),
      );
    }

    testWidgets('renders without crash when no data', (tester) async {
      final state = DisplayState();
      await tester.pumpWidget(buildUnderTest(state));
      expect(find.byType(CogReticle), findsOneWidget);
      state.dispose();
    });

    testWidgets('shows stale indicator when cog is stale', (tester) async {
      final state = DisplayState();
      state.updateCog(CogData(
          x: 0.0, y: 0.0, weightKg: 70.0,
          timestamp: DateTime.now().subtract(const Duration(seconds: 3))));
      await tester.pumpWidget(buildUnderTest(state));
      expect(find.text('STALE'), findsOneWidget);
      state.dispose();
    });

    testWidgets('shows weight when cog present', (tester) async {
      final state = DisplayState();
      state.updateCog(CogData(x: 0.1, y: 0.05, weightKg: 68.5));
      await tester.pumpWidget(buildUnderTest(state));
      expect(find.textContaining('68.5'), findsOneWidget);
      state.dispose();
    });
  });

  group('CogPainterHelper', () {
    test('cogToCanvas maps (0,0) to center', () {
      const size = Size(200, 200);
      final offset = CogPainterHelper.cogToCanvas(0.0, 0.0, size);
      expect(offset.dx, closeTo(100, 0.001));
      expect(offset.dy, closeTo(100, 0.001));
    });

    test('cogToCanvas maps (0.5,0) to right edge', () {
      const size = Size(200, 200);
      final offset = CogPainterHelper.cogToCanvas(0.5, 0.0, size);
      expect(offset.dx, closeTo(200, 0.001));
      expect(offset.dy, closeTo(100, 0.001));
    });

    test('cogToCanvas maps (0,0.5) to top edge (y inverted)', () {
      const size = Size(200, 200);
      final offset = CogPainterHelper.cogToCanvas(0.0, 0.5, size);
      expect(offset.dx, closeTo(100, 0.001));
      expect(offset.dy, closeTo(0, 0.001));
    });

    test('cogToCanvas maps (-0.5,-0.5) to bottom-left', () {
      const size = Size(200, 200);
      final offset = CogPainterHelper.cogToCanvas(-0.5, -0.5, size);
      expect(offset.dx, closeTo(0, 0.001));
      expect(offset.dy, closeTo(200, 0.001));
    });
  });
}
