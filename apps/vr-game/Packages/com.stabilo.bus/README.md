# com.stabilo.bus — Unity Package

ZMQ hot-path subscriber + publisher for the Stabilo platform bus.

## Setup

### 1. Install NetMQ

Drop the following DLLs into `Assets/Plugins/`:

| DLL | Source |
|-----|--------|
| `NetMQ.dll` | NuGet: `NetMQ` ≥ 4.0.1 |
| `AsyncIO.dll` | NuGet: `AsyncIO` ≥ 0.1.70 |

Extract from NuGet with: `nuget install NetMQ -OutputDirectory /tmp/pkgs`  
Copy from `/tmp/pkgs/NetMQ.*/lib/netstandard2.0/`.

### 2. Add the package

In Unity: **Window → Package Manager → + → Add package from disk** → select `package.json` in this folder.

### 3. Usage

```csharp
using Stabilo.Bus;

public class BusManager : MonoBehaviour
{
    StabiloBusClient _bus;

    void Start()
    {
        _bus = new StabiloBusClient(
            subEndpoint: "tcp://127.0.0.1:5551",  // XPUB backend
            pubEndpoint:  "tcp://127.0.0.1:5560"  // XSUB backend
        );
        _bus.OnCogReceived          += OnCog;
        _bus.OnPoseReceived         += OnPose;
        _bus.OnOrientationReceived  += OnOrientation;
        _bus.OnSessionStateChanged  += OnSession;
    }

    void Update() => _bus.Poll();

    void OnDestroy() => _bus?.Dispose();

    void OnCog(CogMessage m)
    {
        // m.X / m.Y — CoG position in metres (+right, +front)
        // m.WeightKg, m.Tared, m.TimestampUs
    }

    void OnOrientation(OrientationMessage m)
    {
        // m.Qw/Qx/Qy/Qz — quaternion
        // m.Lean (rad), m.Twist (rad), m.Conf
    }

    void OnPose(PoseMessage m)
    {
        foreach (var kp in m.Keypoints)
        {
            // kp.Id (COCO-17), kp.X/Y/Z (metres), kp.Conf
        }
    }

    void OnSession(SessionMessage m)
    {
        // m.State: "idle" | "setup" | "calibrate" | "ready" |
        //          "run" | "paused" | "end" | "fault" | "estop"
    }

    // Publish game state back to the bus
    void ReportState(string scene, int score, int level)
        => _bus.PublishGameState(scene, score, level, "playing");
}
```

## Running Tests

**Window → General → Test Runner → EditMode** — select `Stabilo.Bus.Tests` assembly.

## Wire Topics

| Topic | Direction | Payload |
|-------|-----------|---------|
| `cog` | sub | MessagePack — CogMessage |
| `pose` | sub | MessagePack — PoseMessage |
| `orientation` | sub | MessagePack — OrientationMessage |
| `session` | sub | MessagePack — SessionMessage |
| `game` | pub | MessagePack — GameStateMessage |

Proxy ports (default): sub→5551, pub→5560.  
Change in `StabiloBusClient` constructor args or expose as Inspector fields.
