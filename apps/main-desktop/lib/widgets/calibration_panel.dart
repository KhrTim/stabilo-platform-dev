import 'dart:io';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:path/path.dart' as p;
import '../state/calibration_state.dart';
import '../services/repo_paths.dart';
import 'process_log.dart';

class CalibrationPanel extends StatefulWidget {
  const CalibrationPanel({super.key});

  @override
  State<CalibrationPanel> createState() => _CalibrationPanelState();
}

class _CalibrationPanelState extends State<CalibrationPanel> {
  late final TextEditingController _boardOut;
  late final TextEditingController _intr0Out;
  late final TextEditingController _intr1Out;
  late final TextEditingController _stereoOut;
  late final TextEditingController _stereo0In;
  late final TextEditingController _stereo1In;
  late final TextEditingController _verifyIn;

  int _cam0Id = 0;
  int _cam1Id = 1;
  double _autoDelay0 = 0;
  double _autoDelay1 = 0;
  double _stereoAutoDelay = 0;

  int _stereoCam0Id = 0;
  int _stereoCam1Id = 1;

  @override
  void initState() {
    super.initState();
    final root = RepoPaths.repoRoot ?? '';
    _boardOut  = TextEditingController(text: p.join(root, 'charuco_board.png'));
    _intr0Out  = TextEditingController(text: p.join(root, 'calib_cam0.json'));
    _intr1Out  = TextEditingController(text: p.join(root, 'calib_cam1.json'));
    _stereoOut = TextEditingController(text: p.join(root, 'calibration.json'));
    _stereo0In = TextEditingController(text: p.join(root, 'calib_cam0.json'));
    _stereo1In = TextEditingController(text: p.join(root, 'calib_cam1.json'));
    _verifyIn  = TextEditingController(text: RepoPaths.mockCalibPath());
  }

  @override
  void dispose() {
    for (final c in [_boardOut, _intr0Out, _intr1Out, _stereoOut, _stereo0In, _stereo1In, _verifyIn]) {
      c.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final calib = context.watch<CalibrationState>();
    final root = RepoPaths.repoRoot;

    if (root == null) {
      return Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(children: [
            const Icon(Icons.warning_amber, color: Colors.orange),
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                'Cannot locate repo root. Run setup from runbook §8.2 and restart the app.\n'
                '(Looked for services/pose-tracker/.venv/bin/pose-calibrate upward from ${Directory.current.path})',
                style: const TextStyle(fontSize: 12, color: Colors.white70),
              ),
            ),
          ]),
        ),
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text('Camera Calibration',
            style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: 4),
        const Text(
          'Steps 1–2 open a camera preview window. Press SPACE to capture frames, Q to finish and save.',
          style: TextStyle(fontSize: 11, color: Colors.white54),
        ),
        const SizedBox(height: 12),

        // Step 0 — Generate Board
        _CalibCard(
          title: 'Step 0 — Generate ChArUco Board',
          step: CalibStep.generateBoard,
          calib: calib,
          child: Column(
            children: [
              _PathRow(ctrl: _boardOut, label: 'Output PNG',
                  onPick: () => _savePick(_boardOut, 'png', 'charuco_board.png')),
              const SizedBox(height: 8),
              const Text(
                'Print at 100% scale. Measure one square — must be 40 mm ±1 mm.',
                style: TextStyle(fontSize: 11, color: Colors.white54),
              ),
              const SizedBox(height: 8),
              Row(children: [
                Expanded(
                  child: _RunStopButton(
                    step: CalibStep.generateBoard,
                    calib: calib,
                    onRun: () => calib.generateBoard(_boardOut.text),
                  ),
                ),
                if (calib.statusOf(CalibStep.generateBoard) == StepStatus.ok)
                  Padding(
                    padding: const EdgeInsets.only(left: 8),
                    child: TextButton.icon(
                      onPressed: () => _openFile(_boardOut.text),
                      icon: const Icon(Icons.open_in_new, size: 14),
                      label: const Text('Open', style: TextStyle(fontSize: 12)),
                    ),
                  ),
              ]),
            ],
          ),
        ),

        // Step 1 — Camera 0 Intrinsic
        _CalibCard(
          title: 'Step 1 — Camera 0 Intrinsic',
          step: CalibStep.intrinsic0,
          calib: calib,
          child: Column(
            children: [
              Row(children: [
                _CamIdField(label: 'Camera ID', value: _cam0Id,
                    onChanged: (v) => setState(() => _cam0Id = v)),
                const SizedBox(width: 12),
                Expanded(child: _PathRow(ctrl: _intr0Out, label: 'Output JSON',
                    onPick: () => _savePick(_intr0Out, 'json', 'calib_cam0.json'))),
              ]),
              const SizedBox(height: 8),
              _AutoDelayRow(
                label: 'Auto-delay',
                value: _autoDelay0,
                onChanged: (v) => setState(() => _autoDelay0 = v),
              ),
              const SizedBox(height: 8),
              _RunStopButton(
                step: CalibStep.intrinsic0,
                calib: calib,
                onRun: () => calib.runIntrinsic(
                    CalibStep.intrinsic0, _cam0Id, _intr0Out.text, _autoDelay0),
              ),
            ],
          ),
        ),

        // Step 1 — Camera 1 Intrinsic
        _CalibCard(
          title: 'Step 1 — Camera 1 Intrinsic',
          step: CalibStep.intrinsic1,
          calib: calib,
          child: Column(
            children: [
              Row(children: [
                _CamIdField(label: 'Camera ID', value: _cam1Id,
                    onChanged: (v) => setState(() => _cam1Id = v)),
                const SizedBox(width: 12),
                Expanded(child: _PathRow(ctrl: _intr1Out, label: 'Output JSON',
                    onPick: () => _savePick(_intr1Out, 'json', 'calib_cam1.json'))),
              ]),
              const SizedBox(height: 8),
              _AutoDelayRow(
                label: 'Auto-delay',
                value: _autoDelay1,
                onChanged: (v) => setState(() => _autoDelay1 = v),
              ),
              const SizedBox(height: 8),
              _RunStopButton(
                step: CalibStep.intrinsic1,
                calib: calib,
                onRun: () => calib.runIntrinsic(
                    CalibStep.intrinsic1, _cam1Id, _intr1Out.text, _autoDelay1),
              ),
            ],
          ),
        ),

        // Step 2 — Stereo
        _CalibCard(
          title: 'Step 2 — Stereo Calibration',
          step: CalibStep.stereo,
          calib: calib,
          child: Column(
            children: [
              _PathRow(ctrl: _stereo0In, label: 'Cam 0 JSON',
                  onPick: () => _openPick(_stereo0In)),
              const SizedBox(height: 6),
              _PathRow(ctrl: _stereo1In, label: 'Cam 1 JSON',
                  onPick: () => _openPick(_stereo1In)),
              const SizedBox(height: 6),
              Row(children: [
                _CamIdField(label: 'Cam 0 idx', value: _stereoCam0Id,
                    onChanged: (v) => setState(() => _stereoCam0Id = v)),
                const SizedBox(width: 12),
                _CamIdField(label: 'Cam 1 idx', value: _stereoCam1Id,
                    onChanged: (v) => setState(() => _stereoCam1Id = v)),
              ]),
              const SizedBox(height: 6),
              _PathRow(ctrl: _stereoOut, label: 'Output JSON',
                  onPick: () => _savePick(_stereoOut, 'json', 'calibration.json')),
              const SizedBox(height: 8),
              _AutoDelayRow(
                label: 'Auto-delay',
                value: _stereoAutoDelay,
                onChanged: (v) => setState(() => _stereoAutoDelay = v),
              ),
              const SizedBox(height: 8),
              _RunStopButton(
                step: CalibStep.stereo,
                calib: calib,
                onRun: () => calib.runStereo(
                  _stereo0In.text, _stereo1In.text, _stereoOut.text,
                  _stereoCam0Id, _stereoCam1Id, _stereoAutoDelay,
                ),
              ),
            ],
          ),
        ),

        // Step 3 — Verify
        _CalibCard(
          title: 'Step 3 — Verify',
          step: CalibStep.verify,
          calib: calib,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              _PathRow(ctrl: _verifyIn, label: 'Calibration JSON',
                  onPick: () => _openPick(_verifyIn)),
              const SizedBox(height: 8),
              _RunStopButton(
                step: CalibStep.verify,
                calib: calib,
                onRun: () => calib.runVerify(_verifyIn.text),
              ),
              if (calib.verifyResult != null) ...[
                const SizedBox(height: 12),
                _VerifyTable(result: calib.verifyResult!),
              ],
            ],
          ),
        ),
      ],
    );
  }

  Future<void> _openFile(String path) async {
    try {
      if (Platform.isMacOS) {
        await Process.run('open', [path]);
      } else if (Platform.isWindows) {
        await Process.run('explorer', [path]);
      } else {
        await Process.run('xdg-open', [path]);
      }
    } catch (_) {}
  }

  Future<void> _savePick(TextEditingController ctrl, String ext, String name) async {
    final path = await FilePicker.platform
        .saveFile(allowedExtensions: [ext], fileName: name);
    if (path != null) setState(() => ctrl.text = path);
  }

  Future<void> _openPick(TextEditingController ctrl) async {
    final result = await FilePicker.platform.pickFiles(
        type: FileType.custom, allowedExtensions: ['json']);
    if (result != null && result.files.isNotEmpty) {
      final path = result.files.first.path;
      if (path != null) setState(() => ctrl.text = path);
    }
  }
}

// ── Reusable sub-widgets ──────────────────────────────────────────────────────

class _CalibCard extends StatelessWidget {
  final String title;
  final CalibStep step;
  final CalibrationState calib;
  final Widget child;

  const _CalibCard({
    required this.title,
    required this.step,
    required this.calib,
    required this.child,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: ExpansionTile(
        initiallyExpanded: true,
        tilePadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 0),
        childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
        title: Row(children: [
          Expanded(child: Text(title, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600))),
          _StepChip(status: calib.statusOf(step), rms: calib.rmsOf(step)),
        ]),
        children: [
          child,
          if (calib.logLinesOf(step).isNotEmpty) ...[
            const SizedBox(height: 8),
            ProcessLog(lines: calib.logLinesOf(step), height: 100),
          ],
        ],
      ),
    );
  }
}

class _StepChip extends StatelessWidget {
  final StepStatus status;
  final String? rms;
  const _StepChip({required this.status, this.rms});

  @override
  Widget build(BuildContext context) {
    return switch (status) {
      StepStatus.idle    => const Chip(label: Text('Ready', style: TextStyle(fontSize: 10)), visualDensity: VisualDensity.compact, backgroundColor: Colors.transparent),
      StepStatus.running => const Chip(
          label: Row(mainAxisSize: MainAxisSize.min, children: [
            SizedBox(width: 10, height: 10, child: CircularProgressIndicator(strokeWidth: 1.5)),
            SizedBox(width: 6),
            Text('Running', style: TextStyle(fontSize: 10)),
          ]),
          visualDensity: VisualDensity.compact,
        ),
      StepStatus.ok      => Chip(
          label: Text(rms != null ? 'OK  $rms' : 'OK',
              style: const TextStyle(fontSize: 10, color: Colors.white)),
          visualDensity: VisualDensity.compact,
          backgroundColor: Colors.green[700],
        ),
      StepStatus.failed  => const Chip(
          label: Text('Failed', style: TextStyle(fontSize: 10, color: Colors.white)),
          visualDensity: VisualDensity.compact,
          backgroundColor: Colors.red,
        ),
    };
  }
}

class _RunStopButton extends StatelessWidget {
  final CalibStep step;
  final CalibrationState calib;
  final VoidCallback onRun;

  const _RunStopButton({required this.step, required this.calib, required this.onRun});

  @override
  Widget build(BuildContext context) {
    final isActive = calib.activeStep == step;
    if (isActive) {
      return OutlinedButton.icon(
        onPressed: calib.stopActive,
        icon: const Icon(Icons.stop, size: 14, color: Colors.redAccent),
        label: const Text('Stop / Cancel', style: TextStyle(color: Colors.redAccent, fontSize: 12)),
        style: OutlinedButton.styleFrom(side: const BorderSide(color: Colors.redAccent)),
      );
    }
    final busy = calib.isRunning;
    return FilledButton.tonal(
      onPressed: busy ? null : onRun,
      child: const Text('Run', style: TextStyle(fontSize: 12)),
    );
  }
}

class _PathRow extends StatelessWidget {
  final TextEditingController ctrl;
  final String label;
  final VoidCallback onPick;

  const _PathRow({required this.ctrl, required this.label, required this.onPick});

  @override
  Widget build(BuildContext context) {
    return Row(children: [
      Expanded(
        child: TextField(
          controller: ctrl,
          style: const TextStyle(fontSize: 11),
          decoration: InputDecoration(
            labelText: label,
            labelStyle: const TextStyle(fontSize: 11),
            isDense: true,
            contentPadding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
            border: const OutlineInputBorder(),
          ),
        ),
      ),
      const SizedBox(width: 6),
      IconButton(
        onPressed: onPick,
        icon: const Icon(Icons.folder_open, size: 16),
        visualDensity: VisualDensity.compact,
        tooltip: 'Browse',
      ),
    ]);
  }
}

class _AutoDelayRow extends StatelessWidget {
  final String label;
  final double value;
  final ValueChanged<double> onChanged;

  const _AutoDelayRow({required this.label, required this.value, required this.onChanged});

  @override
  Widget build(BuildContext context) {
    return Row(children: [
      SizedBox(
        width: 72,
        child: Text(label, style: const TextStyle(fontSize: 11, color: Colors.white54)),
      ),
      Expanded(
        child: Slider(
          value: value,
          min: 0,
          max: 5,
          divisions: 10,
          onChanged: onChanged,
        ),
      ),
      SizedBox(
        width: 64,
        child: Text(
          value == 0 ? 'Manual' : '${value.toStringAsFixed(1)}s',
          style: const TextStyle(fontSize: 11),
          textAlign: TextAlign.right,
        ),
      ),
    ]);
  }
}

class _CamIdField extends StatelessWidget {
  final String label;
  final int value;
  final ValueChanged<int> onChanged;

  const _CamIdField({required this.label, required this.value, required this.onChanged});

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 80,
      child: TextField(
        keyboardType: TextInputType.number,
        inputFormatters: [FilteringTextInputFormatter.digitsOnly],
        controller: TextEditingController(text: '$value'),
        style: const TextStyle(fontSize: 12),
        onChanged: (s) {
          final n = int.tryParse(s);
          if (n != null) onChanged(n);
        },
        decoration: InputDecoration(
          labelText: label,
          labelStyle: const TextStyle(fontSize: 11),
          isDense: true,
          contentPadding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
          border: const OutlineInputBorder(),
        ),
      ),
    );
  }
}

class _VerifyTable extends StatelessWidget {
  final VerifyResult result;
  const _VerifyTable({required this.result});

  @override
  Widget build(BuildContext context) {
    final rows = result.fields.entries.toList();
    return Container(
      decoration: BoxDecoration(
        border: Border.all(color: Colors.white12),
        borderRadius: BorderRadius.circular(4),
      ),
      child: Table(
        columnWidths: const {0: IntrinsicColumnWidth(), 1: FlexColumnWidth()},
        children: rows.map((e) {
          final isHash = e.key == 'Hash';
          final isBad = isHash && !result.hashOk;
          return TableRow(children: [
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              child: Text(e.key,
                  style: const TextStyle(fontSize: 11, color: Colors.white54)),
            ),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              child: Text(
                e.value,
                style: TextStyle(
                  fontSize: 11,
                  color: isBad
                      ? Colors.redAccent
                      : (isHash ? Colors.greenAccent : Colors.white),
                  fontWeight: isHash ? FontWeight.w600 : FontWeight.normal,
                ),
              ),
            ),
          ]);
        }).toList(),
      ),
    );
  }
}
