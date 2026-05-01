// Decodes raw MessagePack bytes (from ZMQ frame) into typed message structs.
// Uses a minimal hand-rolled reader — no external MsgPack lib required.
// Handles only the subset of MsgPack used by the Stabilo bus.
using System;
using System.Collections.Generic;
using System.Text;

namespace Stabilo.Bus
{
    public static class MessageDecoder
    {
        public static CogMessage DecodeCog(byte[] payload)
        {
            var r = new MsgPackReader(payload);
            var d = r.ReadMap();
            double x = 0, y = 0, z = 0, weightKg = 0;
            double[] sensors = new double[4];
            bool tared = false;
            long ts = 0;
            foreach (var kv in d)
            {
                switch (kv.Key)
                {
                    case "x":          x        = ToDouble(kv.Value); break;
                    case "y":          y        = ToDouble(kv.Value); break;
                    case "z":          z        = ToDouble(kv.Value); break;
                    case "weight_kg":  weightKg = ToDouble(kv.Value); break;
                    case "sensors":    sensors  = ToDoubleArray(kv.Value); break;
                    case "tared":      tared    = (bool)kv.Value; break;
                    case "ts":         ts       = ToLong(kv.Value); break;
                }
            }
            return new CogMessage(x, y, z, weightKg, sensors, tared, ts);
        }

        public static OrientationMessage DecodeOrientation(byte[] payload)
        {
            var r = new MsgPackReader(payload);
            var d = r.ReadMap();
            double qw = 1, qx = 0, qy = 0, qz = 0, lean = 0, twist = 0, conf = 0;
            long frameId = 0, ts = 0;
            foreach (var kv in d)
            {
                switch (kv.Key)
                {
                    case "qw":      qw      = ToDouble(kv.Value); break;
                    case "qx":      qx      = ToDouble(kv.Value); break;
                    case "qy":      qy      = ToDouble(kv.Value); break;
                    case "qz":      qz      = ToDouble(kv.Value); break;
                    case "lean":    lean    = ToDouble(kv.Value); break;
                    case "twist":   twist   = ToDouble(kv.Value); break;
                    case "conf":    conf    = ToDouble(kv.Value); break;
                    case "frame_id": frameId = ToLong(kv.Value); break;
                    case "ts":      ts      = ToLong(kv.Value); break;
                }
            }
            return new OrientationMessage(qw, qx, qy, qz, lean, twist, conf, frameId, ts);
        }

        public static PoseMessage DecodePose(byte[] payload)
        {
            var r = new MsgPackReader(payload);
            var d = r.ReadMap();
            string backend = "", calibHash = "";
            long frameId = 0, ts = 0;
            var kps = new List<Keypoint3D>();
            foreach (var kv in d)
            {
                switch (kv.Key)
                {
                    case "backend":    backend   = (string)kv.Value; break;
                    case "calib_hash": calibHash = (string)kv.Value; break;
                    case "frame_id":   frameId   = ToLong(kv.Value); break;
                    case "ts":         ts        = ToLong(kv.Value); break;
                    case "kps":
                        var rows = (List<object>)kv.Value;
                        foreach (var row in rows)
                        {
                            var cols = (List<object>)row;
                            kps.Add(new Keypoint3D(
                                (int)ToLong(cols[0]),
                                ToDouble(cols[1]), ToDouble(cols[2]),
                                ToDouble(cols[3]), ToDouble(cols[4])));
                        }
                        break;
                }
            }
            return new PoseMessage(backend, calibHash, frameId, kps.ToArray(), ts);
        }

        public static SessionMessage DecodeSession(byte[] payload)
        {
            var r = new MsgPackReader(payload);
            var d = r.ReadMap();
            string state = "idle", sessionId = null, programId = null;
            long ts = 0;
            foreach (var kv in d)
            {
                switch (kv.Key)
                {
                    case "state":      state     = (string)kv.Value; break;
                    case "session_id": sessionId = kv.Value as string; break;
                    case "program_id": programId = kv.Value as string; break;
                    case "ts":         ts        = ToLong(kv.Value); break;
                }
            }
            return new SessionMessage(state, sessionId, programId, ts);
        }

        // ── Encoding ────────────────────────────────────────────────────────

        public static byte[] EncodeGameState(string scene, int score, int level, string status)
        {
            var w = new MsgPackWriter();
            w.WriteMapHeader(7);
            w.WriteStr("v");       w.WriteInt(1);
            w.WriteStr("ts");      w.WriteInt64(DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() * 1000);
            w.WriteStr("src");     w.WriteStr("vr-game");
            w.WriteStr("scene");   w.WriteStr(scene ?? "");
            w.WriteStr("score");   w.WriteInt(score);
            w.WriteStr("level");   w.WriteInt(level);
            w.WriteStr("status");  w.WriteStr(status ?? "playing");
            return w.ToArray();
        }

        // ── Helpers ──────────────────────────────────────────────────────────

        private static double ToDouble(object v) => v switch
        {
            double d  => d,
            float  f  => f,
            long   l  => l,
            int    i  => i,
            _          => Convert.ToDouble(v),
        };

        private static long ToLong(object v) => v switch
        {
            long   l => l,
            int    i => i,
            _        => Convert.ToInt64(v),
        };

        private static double[] ToDoubleArray(object v)
        {
            var list = (List<object>)v;
            var arr  = new double[list.Count];
            for (int i = 0; i < list.Count; i++) arr[i] = ToDouble(list[i]);
            return arr;
        }
    }

    // ── Minimal MessagePack reader ───────────────────────────────────────────

    internal class MsgPackReader
    {
        private readonly byte[] _buf;
        private int _pos;

        public MsgPackReader(byte[] buf) { _buf = buf; _pos = 0; }

        public Dictionary<string, object> ReadMap()
        {
            byte b = Next();
            int count;
            if ((b & 0xf0) == 0x80)      count = b & 0x0f;
            else if (b == 0xde)           count = (Next() << 8) | Next();
            else throw new FormatException($"Expected map at byte 0x{b:x2}");

            var d = new Dictionary<string, object>(count);
            for (int i = 0; i < count; i++)
                d[ReadString()] = ReadValue();
            return d;
        }

        private object ReadValue()
        {
            byte b = Peek();
            if ((b & 0x80) == 0)         { Next(); return (long)b; }           // positive fixint
            if ((b & 0xe0) == 0xe0)      { Next(); return (long)(sbyte)b; }    // negative fixint
            if ((b & 0xe0) == 0xa0)      return ReadString();                  // fixstr
            if ((b & 0xf0) == 0x90)      return ReadArray();                   // fixarray
            if ((b & 0xf0) == 0x80)      { var d = ReadMap(); return d; }      // fixmap
            Next();
            return b switch
            {
                0xc2 => (object)false,
                0xc3 => true,
                0xca => ReadFloat32(),
                0xcb => ReadFloat64(),
                0xcc => (long)Next(),
                0xcd => (long)((Next() << 8) | Next()),
                0xce => (long)(((uint)Next() << 24) | ((uint)Next() << 16) | ((uint)Next() << 8) | Next()),
                0xd0 => (long)(sbyte)Next(),
                0xd1 => (long)(short)((Next() << 8) | Next()),
                0xd2 => (long)(int)(((uint)Next() << 24) | ((uint)Next() << 16) | ((uint)Next() << 8) | Next()),
                0xd3 => ReadInt64(),
                0xd9 => ReadStr8(),
                0xda => ReadStr16(),
                _    => throw new FormatException($"Unsupported MsgPack byte 0x{b:x2}"),
            };
        }

        private string ReadString()
        {
            byte b = Peek();
            if ((b & 0xe0) == 0xa0) { Next(); int n = b & 0x1f; return Encoding.UTF8.GetString(Read(n)); }
            Next();
            if (b == 0xd9) return ReadStr8();
            if (b == 0xda) return ReadStr16();
            throw new FormatException($"Expected string at 0x{b:x2}");
        }

        private string ReadStr8()  { int n = Next(); return Encoding.UTF8.GetString(Read(n)); }
        private string ReadStr16() { int n = (Next() << 8) | Next(); return Encoding.UTF8.GetString(Read(n)); }

        private List<object> ReadArray()
        {
            byte b = Next();
            int count = (b & 0xf0) == 0x90 ? b & 0x0f
                      : b == 0xdc          ? (Next() << 8) | Next()
                      : throw new FormatException($"Expected array at 0x{b:x2}");
            var list = new List<object>(count);
            for (int i = 0; i < count; i++) list.Add(ReadValue());
            return list;
        }

        private float  ReadFloat32() { var b = Read(4); Array.Reverse(b); return BitConverter.ToSingle(b, 0); }
        private double ReadFloat64() { var b = Read(8); Array.Reverse(b); return BitConverter.ToDouble(b, 0); }
        private long   ReadInt64()
        {
            long v = 0;
            for (int i = 0; i < 8; i++) v = (v << 8) | Next();
            return v;
        }

        private byte   Next()      => _buf[_pos++];
        private byte   Peek()      => _buf[_pos];
        private byte[] Read(int n) { var b = new byte[n]; Array.Copy(_buf, _pos, b, 0, n); _pos += n; return b; }
    }

    // ── Minimal MessagePack writer ───────────────────────────────────────────

    internal class MsgPackWriter
    {
        private readonly List<byte> _buf = new List<byte>();

        public void WriteMapHeader(int n)
        {
            if (n <= 15) _buf.Add((byte)(0x80 | n));
            else { _buf.Add(0xde); _buf.Add((byte)(n >> 8)); _buf.Add((byte)n); }
        }

        public void WriteStr(string s)
        {
            var bytes = Encoding.UTF8.GetBytes(s);
            if (bytes.Length <= 31) _buf.Add((byte)(0xa0 | bytes.Length));
            else { _buf.Add(0xd9); _buf.Add((byte)bytes.Length); }
            _buf.AddRange(bytes);
        }

        public void WriteInt(int v)
        {
            if (v >= 0 && v <= 127) { _buf.Add((byte)v); }
            else { _buf.Add(0xd2); _buf.Add((byte)(v >> 24)); _buf.Add((byte)(v >> 16)); _buf.Add((byte)(v >> 8)); _buf.Add((byte)v); }
        }

        public void WriteInt64(long v)
        {
            _buf.Add(0xd3);
            for (int i = 7; i >= 0; i--) _buf.Add((byte)(v >> (8 * i)));
        }

        public byte[] ToArray() => _buf.ToArray();
    }
}
