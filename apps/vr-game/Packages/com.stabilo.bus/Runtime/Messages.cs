// Stabilo bus message types decoded from MessagePack hot-path frames.
// All values use SI units (metres, radians, kg) matching the wire schema.
using System;
using System.Collections.Generic;

namespace Stabilo.Bus
{
    public readonly struct CogMessage
    {
        public readonly double X;          // metres, +right
        public readonly double Y;          // metres, +front
        public readonly double Z;          // reserved
        public readonly double WeightKg;
        public readonly double[] Sensors;  // [tl, tr, bl, br] kg
        public readonly bool   Tared;
        public readonly long   TimestampUs;

        public CogMessage(double x, double y, double z, double weightKg,
                          double[] sensors, bool tared, long timestampUs)
        {
            X = x; Y = y; Z = z; WeightKg = weightKg;
            Sensors = sensors; Tared = tared; TimestampUs = timestampUs;
        }
    }

    public readonly struct Keypoint3D
    {
        public readonly int    Id;
        public readonly double X, Y, Z;
        public readonly double Conf;

        public Keypoint3D(int id, double x, double y, double z, double conf)
        { Id = id; X = x; Y = y; Z = z; Conf = conf; }
    }

    public readonly struct PoseMessage
    {
        public readonly string      Backend;
        public readonly string      CalibHash;
        public readonly long        FrameId;
        public readonly Keypoint3D[] Keypoints;
        public readonly long        TimestampUs;

        public PoseMessage(string backend, string calibHash, long frameId,
                           Keypoint3D[] keypoints, long timestampUs)
        {
            Backend = backend; CalibHash = calibHash; FrameId = frameId;
            Keypoints = keypoints; TimestampUs = timestampUs;
        }
    }

    public readonly struct OrientationMessage
    {
        public readonly double Qw, Qx, Qy, Qz;
        public readonly double Lean;   // radians, positive = forward
        public readonly double Twist;  // radians around vertical
        public readonly double Conf;
        public readonly long   FrameId;
        public readonly long   TimestampUs;

        public OrientationMessage(double qw, double qx, double qy, double qz,
                                  double lean, double twist, double conf,
                                  long frameId, long timestampUs)
        {
            Qw = qw; Qx = qx; Qy = qy; Qz = qz;
            Lean = lean; Twist = twist; Conf = conf;
            FrameId = frameId; TimestampUs = timestampUs;
        }
    }

    public readonly struct SessionMessage
    {
        public readonly string State;
        public readonly string SessionId;
        public readonly string ProgramId;
        public readonly long   TimestampUs;

        public SessionMessage(string state, string sessionId, string programId, long timestampUs)
        { State = state; SessionId = sessionId; ProgramId = programId; TimestampUs = timestampUs; }
    }

    public readonly struct GameStateMessage
    {
        public readonly string Scene;
        public readonly int    Score;
        public readonly int    Level;
        public readonly string Status;  // "playing" / "paused" / "ended"
    }
}
