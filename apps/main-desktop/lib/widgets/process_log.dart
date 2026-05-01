import 'package:flutter/material.dart';

/// Scrollable terminal-style log that auto-scrolls as new lines arrive.
/// Pass updated [lines] on each rebuild; the widget scrolls when length changes.
class ProcessLog extends StatefulWidget {
  final List<String> lines;
  final double height;

  const ProcessLog({super.key, required this.lines, this.height = 120});

  @override
  State<ProcessLog> createState() => _ProcessLogState();
}

class _ProcessLogState extends State<ProcessLog> {
  final _ctrl = ScrollController();

  @override
  void didUpdateWidget(ProcessLog old) {
    super.didUpdateWidget(old);
    if (widget.lines.length != old.lines.length) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_ctrl.hasClients) {
          _ctrl.jumpTo(_ctrl.position.maxScrollExtent);
        }
      });
    }
  }

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      height: widget.height,
      decoration: BoxDecoration(
        color: const Color(0xFF0D0D0D),
        borderRadius: BorderRadius.circular(4),
        border: Border.all(color: Colors.white12),
      ),
      child: widget.lines.isEmpty
          ? const Center(
              child: Text('No output yet.',
                  style: TextStyle(color: Colors.white24, fontSize: 11)))
          : ListView.builder(
              controller: _ctrl,
              padding: const EdgeInsets.all(8),
              itemCount: widget.lines.length,
              itemBuilder: (_, i) => Text(
                widget.lines[i],
                style: const TextStyle(
                  fontFamily: 'monospace',
                  fontSize: 11,
                  height: 1.4,
                  color: Color(0xFF80FF80),
                ),
              ),
            ),
    );
  }
}
