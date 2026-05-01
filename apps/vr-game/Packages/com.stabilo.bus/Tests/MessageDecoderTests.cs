// Unity Test Runner (NUnit) — MessagePack round-trip tests.
// Run via Window > General > Test Runner > EditMode.
using System;
using System.Collections.Generic;
using NUnit.Framework;
using Stabilo.Bus;

namespace Stabilo.Bus.Tests
{
    [TestFixture]
    public class MessageDecoderTests
    {
        // ── Helpers ───────────────────────────────────────────────────────────

        // Build a minimal fixmap MessagePack payload by hand.
        // This lets tests stay independent of MessageDecoder's own encoder.
        private static byte[] BuildMap(params (string key, object val)[] fields)
        {
            var w = new MsgPackTestWriter();
            w.WriteMapHeader(fields.Length);
            foreach (var (k, v) in fields)
            {
                w.WriteStr(k);
                switch (v)
                {
                    case double d: w.WriteFloat64(d); break;
                    case float  f: w.WriteFloat32(f); break;
                    case long   l: w.WriteInt64(l);   break;
                    case int    i: w.WriteInt(i);     break;
                    case bool   b: w.WriteBool(b);    break;
                    case string s: w.WriteStr(s);     break;
                    default: throw new ArgumentException($"Unsupported type {v?.GetType()}");
                }
            }
            return w.ToArray();
        }

        // ── CogMessage ────────────────────────────────────────────────────────

        [Test]
        public void DecodeCog_AllFields()
        {
            var payload = BuildMap(
                ("x", 0.12), ("y", -0.34), ("z", 0.0),
                ("weight_kg", 72.5), ("tared", true), ("ts", 1_000_000L));
            // sensors field omitted — expect default zeros

            var msg = MessageDecoder.DecodeCog(payload);

            Assert.AreEqual(0.12,     msg.X,        1e-9);
            Assert.AreEqual(-0.34,    msg.Y,        1e-9);
            Assert.AreEqual(72.5,     msg.WeightKg, 1e-9);
            Assert.IsTrue(msg.Tared);
            Assert.AreEqual(1_000_000L, msg.TimestampUs);
        }

        [Test]
        public void DecodeCog_IntegerTimestamp()
        {
            var payload = BuildMap(("x", 0.0), ("y", 0.0), ("z", 0.0),
                                   ("weight_kg", 0.0), ("tared", false), ("ts", 999L));
            var msg = MessageDecoder.DecodeCog(payload);
            Assert.AreEqual(999L, msg.TimestampUs);
        }

        // ── OrientationMessage ────────────────────────────────────────────────

        [Test]
        public void DecodeOrientation_Identity()
        {
            var payload = BuildMap(
                ("qw", 1.0), ("qx", 0.0), ("qy", 0.0), ("qz", 0.0),
                ("lean", 0.0), ("twist", 0.0), ("conf", 0.95),
                ("frame_id", 42L), ("ts", 5_000_000L));

            var msg = MessageDecoder.DecodeOrientation(payload);

            Assert.AreEqual(1.0,       msg.Qw,       1e-9);
            Assert.AreEqual(0.0,       msg.Qx,       1e-9);
            Assert.AreEqual(0.95,      msg.Conf,     1e-9);
            Assert.AreEqual(42L,       msg.FrameId);
            Assert.AreEqual(5_000_000L, msg.TimestampUs);
        }

        [Test]
        public void DecodeOrientation_MissingFieldsUseDefaults()
        {
            // Only ts provided — all rotation fields default to identity
            var payload = BuildMap(("ts", 1L));
            var msg = MessageDecoder.DecodeOrientation(payload);
            Assert.AreEqual(1.0, msg.Qw, 1e-9);  // default qw=1
        }

        // ── PoseMessage ───────────────────────────────────────────────────────

        [Test]
        public void DecodePose_SingleKeypoint()
        {
            // Manually build the kps array: [[id, x, y, z, conf]]
            var w = new MsgPackTestWriter();
            w.WriteMapHeader(4);
            w.WriteStr("backend");   w.WriteStr("yolo");
            w.WriteStr("calib_hash"); w.WriteStr("abc123");
            w.WriteStr("ts");        w.WriteInt64(7L);
            w.WriteStr("kps");
            w.WriteArrayHeader(1);   // outer array: 1 keypoint
            w.WriteArrayHeader(5);   // inner array: [id, x, y, z, conf]
            w.WriteInt(0);           // id
            w.WriteFloat64(0.5);     // x
            w.WriteFloat64(1.2);     // y
            w.WriteFloat64(3.0);     // z
            w.WriteFloat64(0.88);    // conf

            var msg = MessageDecoder.DecodePose(w.ToArray());

            Assert.AreEqual("yolo",   msg.Backend);
            Assert.AreEqual("abc123", msg.CalibHash);
            Assert.AreEqual(7L,       msg.TimestampUs);
            Assert.AreEqual(1,        msg.Keypoints.Length);
            var kp = msg.Keypoints[0];
            Assert.AreEqual(0,    kp.Id);
            Assert.AreEqual(0.5,  kp.X, 1e-9);
            Assert.AreEqual(0.88, kp.Conf, 1e-9);
        }

        [Test]
        public void DecodePose_EmptyKeypoints()
        {
            var w = new MsgPackTestWriter();
            w.WriteMapHeader(2);
            w.WriteStr("ts"); w.WriteInt64(0L);
            w.WriteStr("kps");
            w.WriteArrayHeader(0);

            var msg = MessageDecoder.DecodePose(w.ToArray());
            Assert.AreEqual(0, msg.Keypoints.Length);
        }

        // ── SessionMessage ────────────────────────────────────────────────────

        [Test]
        public void DecodeSession_RunState()
        {
            var payload = BuildMap(
                ("state", "run"), ("session_id", "s-001"),
                ("program_id", "p-rehab"), ("ts", 8L));

            var msg = MessageDecoder.DecodeSession(payload);

            Assert.AreEqual("run",     msg.State);
            Assert.AreEqual("s-001",   msg.SessionId);
            Assert.AreEqual("p-rehab", msg.ProgramId);
            Assert.AreEqual(8L,        msg.TimestampUs);
        }

        [Test]
        public void DecodeSession_NullOptionalFields()
        {
            var payload = BuildMap(("state", "idle"), ("ts", 1L));
            var msg = MessageDecoder.DecodeSession(payload);
            Assert.AreEqual("idle", msg.State);
            Assert.IsNull(msg.SessionId);
            Assert.IsNull(msg.ProgramId);
        }

        // ── EncodeGameState / round-trip ──────────────────────────────────────

        [Test]
        public void EncodeGameState_ProducesNonEmptyBytes()
        {
            var bytes = MessageDecoder.EncodeGameState("balance", 42, 3, "playing");
            Assert.IsNotNull(bytes);
            Assert.Greater(bytes.Length, 0);
        }

        [Test]
        public void EncodeGameState_ContainsExpectedStrings()
        {
            // Check that key strings are present in the encoded bytes (utf-8).
            var bytes = MessageDecoder.EncodeGameState("my_scene", 10, 2, "paused");
            var str = System.Text.Encoding.UTF8.GetString(bytes);
            StringAssert.Contains("my_scene", str);
            StringAssert.Contains("paused",   str);
            StringAssert.Contains("vr-game",  str);
        }
    }

    // ── Minimal writer for test payloads ──────────────────────────────────────
    // Mirrors MsgPackWriter but adds float32, float64, array header, bool.

    internal class MsgPackTestWriter
    {
        private readonly System.Collections.Generic.List<byte> _buf = new System.Collections.Generic.List<byte>();

        public void WriteMapHeader(int n)
        {
            if (n <= 15) _buf.Add((byte)(0x80 | n));
            else { _buf.Add(0xde); _buf.Add((byte)(n >> 8)); _buf.Add((byte)n); }
        }

        public void WriteArrayHeader(int n)
        {
            if (n <= 15) _buf.Add((byte)(0x90 | n));
            else { _buf.Add(0xdc); _buf.Add((byte)(n >> 8)); _buf.Add((byte)n); }
        }

        public void WriteStr(string s)
        {
            var b = System.Text.Encoding.UTF8.GetBytes(s);
            if (b.Length <= 31) _buf.Add((byte)(0xa0 | b.Length));
            else { _buf.Add(0xd9); _buf.Add((byte)b.Length); }
            _buf.AddRange(b);
        }

        public void WriteInt(int v)
        {
            if (v >= 0 && v <= 127) _buf.Add((byte)v);
            else { _buf.Add(0xd2); _buf.Add((byte)(v >> 24)); _buf.Add((byte)(v >> 16)); _buf.Add((byte)(v >> 8)); _buf.Add((byte)v); }
        }

        public void WriteInt64(long v)
        {
            _buf.Add(0xd3);
            for (int i = 7; i >= 0; i--) _buf.Add((byte)(v >> (8 * i)));
        }

        public void WriteFloat32(float v)
        {
            _buf.Add(0xca);
            var b = BitConverter.GetBytes(v); Array.Reverse(b); _buf.AddRange(b);
        }

        public void WriteFloat64(double v)
        {
            _buf.Add(0xcb);
            var b = BitConverter.GetBytes(v); Array.Reverse(b); _buf.AddRange(b);
        }

        public void WriteBool(bool v) => _buf.Add(v ? (byte)0xc3 : (byte)0xc2);

        public byte[] ToArray() => _buf.ToArray();
    }
}
