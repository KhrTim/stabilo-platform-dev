import 'package:flutter/material.dart';

/// Bus message log panel — shows ZMQ/MQTT events in real time.
/// Initially shows mock messages; Phase 1 wires to real bus.
class BusLog extends StatefulWidget {
  const BusLog({super.key});

  @override
  State<BusLog> createState() => _BusLogState();
}

class _BusLogState extends State<BusLog> {
  final _entries = <_LogEntry>[];
  final _scroll = ScrollController();

  void addEntry(String topic, String summary, {bool isError = false}) {
    setState(() {
      _entries.add(_LogEntry(
        time: DateTime.now(),
        topic: topic,
        summary: summary,
        isError: isError,
      ));
      if (_entries.length > 500) _entries.removeAt(0);
    });
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scroll.hasClients) {
        _scroll.jumpTo(_scroll.position.maxScrollExtent);
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Container(
          color: Theme.of(context).colorScheme.surfaceContainerHighest,
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
          child: Row(
            children: [
              Text('Bus Log', style: Theme.of(context).textTheme.titleSmall),
              const Spacer(),
              TextButton(
                onPressed: () => setState(() => _entries.clear()),
                child: const Text('Clear'),
              ),
            ],
          ),
        ),
        Expanded(
          child: _entries.isEmpty
              ? const Center(
                  child: Text('No messages yet.',
                      style: TextStyle(color: Colors.white38)))
              : ListView.builder(
                  controller: _scroll,
                  itemCount: _entries.length,
                  itemBuilder: (ctx, i) => _EntryTile(entry: _entries[i]),
                ),
        ),
      ],
    );
  }
}

class _LogEntry {
  final DateTime time;
  final String topic;
  final String summary;
  final bool isError;
  _LogEntry({required this.time, required this.topic, required this.summary,
      required this.isError});
}

class _EntryTile extends StatelessWidget {
  const _EntryTile({required this.entry});
  final _LogEntry entry;

  @override
  Widget build(BuildContext context) {
    final ts = '${entry.time.hour.toString().padLeft(2, '0')}:'
        '${entry.time.minute.toString().padLeft(2, '0')}:'
        '${entry.time.second.toString().padLeft(2, '0')}.'
        '${(entry.time.millisecond ~/ 10).toString().padLeft(2, '0')}';
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 1),
      child: Row(children: [
        Text(ts, style: const TextStyle(color: Colors.white38, fontSize: 11,
            fontFamily: 'monospace')),
        const SizedBox(width: 8),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
          decoration: BoxDecoration(
            color: (entry.isError ? Colors.red : Colors.blueGrey).withOpacity(0.3),
            borderRadius: BorderRadius.circular(4),
          ),
          child: Text(entry.topic,
              style: const TextStyle(fontSize: 11, fontFamily: 'monospace')),
        ),
        const SizedBox(width: 8),
        Expanded(
          child: Text(entry.summary,
              style: TextStyle(
                  fontSize: 12,
                  color: entry.isError ? Colors.redAccent : Colors.white70,
                  fontFamily: 'monospace'),
              overflow: TextOverflow.ellipsis),
        ),
      ]),
    );
  }
}
