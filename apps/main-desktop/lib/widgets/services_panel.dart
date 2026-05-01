import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/services_state.dart';
import 'process_log.dart';

class ServicesPanel extends StatelessWidget {
  const ServicesPanel({super.key});

  @override
  Widget build(BuildContext context) {
    final svc = context.watch<ServicesState>();
    final anyRunning = svc.services.any((e) =>
        e.status == ServiceStatus.running || e.status == ServiceStatus.starting);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        // Header
        Row(
          children: [
            Text('Backend Services',
                style: Theme.of(context).textTheme.titleMedium),
            const Spacer(),
            if (svc.startingAll)
              const Padding(
                padding: EdgeInsets.only(right: 8),
                child: SizedBox(
                    width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2)),
              ),
            FilledButton.tonal(
              onPressed: svc.startingAll
                  ? null
                  : () => svc.startAll(),
              child: const Text('Start All', style: TextStyle(fontSize: 12)),
            ),
            const SizedBox(width: 8),
            OutlinedButton(
              onPressed: anyRunning ? () => svc.stopAll() : null,
              child: const Text('Stop All', style: TextStyle(fontSize: 12)),
            ),
          ],
        ),
        const SizedBox(height: 8),
        ...svc.services.map((entry) => _ServiceRow(entry: entry)),
      ],
    );
  }
}

class _ServiceRow extends StatelessWidget {
  final ServiceEntry entry;
  const _ServiceRow({required this.entry});

  @override
  Widget build(BuildContext context) {
    final svc = context.read<ServicesState>();
    final isRunning = entry.status == ServiceStatus.running;
    final isStarting = entry.status == ServiceStatus.starting;
    final canStop = isRunning || isStarting;
    final canStart = !isRunning && !isStarting;

    return Card(
      margin: const EdgeInsets.symmetric(vertical: 3),
      child: ExpansionTile(
        tilePadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 0),
        childrenPadding: const EdgeInsets.fromLTRB(12, 0, 12, 8),
        leading: _StatusDot(status: entry.status),
        title: Text(entry.displayName,
            style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w500)),
        subtitle: Text(entry.note,
            style: const TextStyle(fontSize: 11, color: Colors.white38)),
        trailing: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (isStarting)
              const Padding(
                padding: EdgeInsets.only(right: 8),
                child: SizedBox(
                    width: 12, height: 12, child: CircularProgressIndicator(strokeWidth: 1.5)),
              ),
            SizedBox(
              width: 56,
              height: 28,
              child: canStop
                  ? OutlinedButton(
                      onPressed: () => svc.stop(entry.id),
                      style: OutlinedButton.styleFrom(
                          padding: EdgeInsets.zero,
                          side: const BorderSide(color: Colors.redAccent)),
                      child: const Text('Stop',
                          style: TextStyle(fontSize: 11, color: Colors.redAccent)),
                    )
                  : FilledButton.tonal(
                      onPressed: canStart ? () => svc.start(entry.id) : null,
                      style: FilledButton.styleFrom(padding: EdgeInsets.zero),
                      child: const Text('Start', style: TextStyle(fontSize: 11)),
                    ),
            ),
            const Icon(Icons.expand_more, size: 16), // hint for ExpansionTile
          ],
        ),
        children: [
          ProcessLog(lines: entry.log, height: 100),
        ],
      ),
    );
  }
}

class _StatusDot extends StatelessWidget {
  final ServiceStatus status;
  const _StatusDot({required this.status});

  @override
  Widget build(BuildContext context) {
    final color = switch (status) {
      ServiceStatus.idle     => Colors.grey,
      ServiceStatus.starting => Colors.blueAccent,
      ServiceStatus.running  => Colors.greenAccent,
      ServiceStatus.stopped  => Colors.orange,
      ServiceStatus.failed   => Colors.redAccent,
    };
    return Container(
      width: 10,
      height: 10,
      decoration: BoxDecoration(
        color: color,
        shape: BoxShape.circle,
        boxShadow: status == ServiceStatus.running
            ? [BoxShadow(color: color.withAlpha(100), blurRadius: 6, spreadRadius: 2)]
            : null,
      ),
    );
  }
}
