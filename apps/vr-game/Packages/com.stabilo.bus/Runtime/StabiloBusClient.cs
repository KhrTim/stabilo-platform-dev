// ZMQ subscriber + publisher for the Stabilo hot-path bus.
// Drop into a GameObject; call Poll() from Update(); subscribe to events.
// Requires NetMQ (via com.unity.nuget.newtonsoft-json or direct DLL drop).
// See README.md for setup instructions.
using System;
using System.Collections.Concurrent;
using System.Threading;
using NetMQ;
using NetMQ.Sockets;

namespace Stabilo.Bus
{
    public sealed class StabiloBusClient : IDisposable
    {
        // ── Events ───────────────────────────────────────────────────────────
        public event Action<CogMessage>         OnCogReceived;
        public event Action<PoseMessage>        OnPoseReceived;
        public event Action<OrientationMessage> OnOrientationReceived;
        public event Action<SessionMessage>     OnSessionStateChanged;

        // ── Private state ────────────────────────────────────────────────────
        private readonly ConcurrentQueue<Action> _mainThreadQueue = new ConcurrentQueue<Action>();
        private SubscriberSocket  _sub;
        private PublisherSocket   _pub;
        private Thread            _recvThread;
        private volatile bool     _running;

        // ── Construction / lifecycle ─────────────────────────────────────────

        /// <param name="subEndpoint">ZMQ XPUB backend, e.g. "tcp://127.0.0.1:5551"</param>
        /// <param name="pubEndpoint">ZMQ XSUB backend, e.g. "tcp://127.0.0.1:5560"</param>
        public StabiloBusClient(string subEndpoint = "tcp://127.0.0.1:5551",
                                string pubEndpoint  = "tcp://127.0.0.1:5560")
        {
            _sub = new SubscriberSocket();
            _sub.Connect(subEndpoint);
            _sub.Subscribe("cog");
            _sub.Subscribe("pose");
            _sub.Subscribe("orientation");
            _sub.Subscribe("session");

            _pub = new PublisherSocket();
            _pub.Connect(pubEndpoint);

            _running    = true;
            _recvThread = new Thread(ReceiveLoop) { IsBackground = true, Name = "StabiloBusRecv" };
            _recvThread.Start();
        }

        // ── Poll — call from Unity Update() ──────────────────────────────────

        public void Poll()
        {
            while (_mainThreadQueue.TryDequeue(out var action))
                action();
        }

        // ── Publish ───────────────────────────────────────────────────────────

        public void PublishGameState(string scene, int score, int level, string status = "playing")
        {
            var payload = MessageDecoder.EncodeGameState(scene, score, level, status);
            _pub.SendMoreFrame("game").SendFrame(payload);
        }

        // ── Receive loop (background thread) ─────────────────────────────────

        private void ReceiveLoop()
        {
            while (_running)
            {
                try
                {
                    if (!_sub.TryReceiveFrameString(TimeSpan.FromMilliseconds(100), out var topic))
                        continue;

                    if (!_sub.TryReceiveFrameBytes(out var payload))
                        continue;

                    switch (topic)
                    {
                        case "cog":
                        {
                            var msg = MessageDecoder.DecodeCog(payload);
                            _mainThreadQueue.Enqueue(() => OnCogReceived?.Invoke(msg));
                            break;
                        }
                        case "pose":
                        {
                            var msg = MessageDecoder.DecodePose(payload);
                            _mainThreadQueue.Enqueue(() => OnPoseReceived?.Invoke(msg));
                            break;
                        }
                        case "orientation":
                        {
                            var msg = MessageDecoder.DecodeOrientation(payload);
                            _mainThreadQueue.Enqueue(() => OnOrientationReceived?.Invoke(msg));
                            break;
                        }
                        case "session":
                        {
                            var msg = MessageDecoder.DecodeSession(payload);
                            _mainThreadQueue.Enqueue(() => OnSessionStateChanged?.Invoke(msg));
                            break;
                        }
                    }
                }
                catch (Exception e) when (_running)
                {
                    UnityEngine.Debug.LogWarning($"[StabiloBus] recv error: {e.Message}");
                }
            }
        }

        // ── IDisposable ───────────────────────────────────────────────────────

        public void Dispose()
        {
            _running = false;
            _recvThread?.Join(500);
            _sub?.Dispose();
            _pub?.Dispose();
            NetMQConfig.Cleanup(false);
        }
    }
}
