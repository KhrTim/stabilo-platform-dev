import 'package:flutter/foundation.dart';

enum ConnectionStatus { disconnected, connecting, connected, error }

class DoctorCogData {
  final double x;
  final double y;
  final double weightKg;
  final DateTime timestamp;

  DoctorCogData({required this.x, required this.y, required this.weightKg, DateTime? timestamp})
      : timestamp = timestamp ?? DateTime.now();
}

class DoctorState extends ChangeNotifier {
  String? _selectedProgramId;
  String _sessionState = 'idle';
  String? _sessionId;
  String? _programId;
  DoctorCogData? _cog;
  ConnectionStatus _connectionStatus = ConnectionStatus.disconnected;

  String? get selectedProgramId => _selectedProgramId;
  String get sessionState => _sessionState;
  String? get sessionId => _sessionId;
  String? get programId => _programId;
  DoctorCogData? get cog => _cog;
  ConnectionStatus get connectionStatus => _connectionStatus;

  bool get canStart =>
      _sessionState == 'idle' && _selectedProgramId != null;

  bool get canStop =>
      _sessionState == 'run' || _sessionState == 'paused';

  bool get canPause => _sessionState == 'run';

  bool get canResume => _sessionState == 'paused';

  void selectProgram(String id) {
    _selectedProgramId = id;
    notifyListeners();
  }

  void updateSessionState(String state, {required String? sessionId, required String? programId}) {
    _sessionState = state;
    _sessionId = sessionId;
    _programId = programId;
    notifyListeners();
  }

  void updateCog(DoctorCogData data) {
    _cog = data;
    notifyListeners();
  }

  void setConnectionStatus(ConnectionStatus status) {
    _connectionStatus = status;
    notifyListeners();
  }
}
