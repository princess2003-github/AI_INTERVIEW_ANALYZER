import { useCallback, useEffect, useRef, useState } from "react";
import { Camera, CameraOff, Mic, MicOff, ShieldCheck, Video } from "lucide-react";

/**
 * Local-only Camera & Microphone presence preview for interview simulation.
 * Strictly uses getUserMedia + Web Audio AnalyserNode for live preview/metering.
 * Never uses MediaRecorder and never stores or transmits audio/video streams.
 */
export default function InterviewMediaPreview({ autoStart = false, compact = false }) {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const audioCtxRef = useRef(null);
  const animFrameRef = useRef(null);

  const [active, setActive] = useState(false);
  const [camEnabled, setCamEnabled] = useState(true);
  const [micEnabled, setMicEnabled] = useState(true);
  const [micLevel, setMicLevel] = useState(0);
  const [errorMsg, setErrorMsg] = useState("");
  const [starting, setStarting] = useState(false);

  const stopMedia = useCallback(() => {
    if (animFrameRef.current) {
      cancelAnimationFrame(animFrameRef.current);
      animFrameRef.current = null;
    }
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => {});
      audioCtxRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setActive(false);
    setMicLevel(0);
  }, []);

  const startMedia = useCallback(async () => {
    if (!navigator.mediaDevices?.getUserMedia) {
      setErrorMsg("Camera/microphone API is not supported in this browser or context.");
      return;
    }
    setStarting(true);
    setErrorMsg("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 360 } },
        audio: true,
      });
      streamRef.current = stream;

      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }

      // Local-only Web Audio API meter (no MediaRecorder, no storage)
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (AudioCtx && stream.getAudioTracks().length > 0) {
        const ctx = new AudioCtx();
        audioCtxRef.current = ctx;
        const source = ctx.createMediaStreamSource(stream);
        const analyser = ctx.createAnalyser();
        analyser.fftSize = 256;
        source.connect(analyser);
        const dataArray = new Uint8Array(analyser.frequencyBinCount);

        const updateMeter = () => {
          if (!streamRef.current) return;
          analyser.getByteTimeDomainData(dataArray);
          let sumSq = 0;
          for (let i = 0; i < dataArray.length; i += 1) {
            const norm = (dataArray[i] - 128) / 128;
            sumSq += norm * norm;
          }
          const rms = Math.sqrt(sumSq / dataArray.length);
          setMicLevel(Math.min(100, Math.round(rms * 280)));
          animFrameRef.current = requestAnimationFrame(updateMeter);
        };
        updateMeter();
      }

      setCamEnabled(true);
      setMicEnabled(true);
      setActive(true);
    } catch (err) {
      setErrorMsg(
        err?.name === "NotAllowedError"
          ? "Camera/microphone permission was denied. You can still complete the interview using text."
          : err?.message || "Unable to access camera or microphone."
      );
      stopMedia();
    } finally {
      setStarting(false);
    }
  }, [stopMedia]);

  useEffect(() => {
    if (autoStart) {
      startMedia();
    }
    return () => {
      stopMedia();
    };
  }, [autoStart, startMedia, stopMedia]);

  useEffect(() => {
    if (active && videoRef.current && streamRef.current) {
      videoRef.current.srcObject = streamRef.current;
    }
  }, [active]);

  const toggleCamera = () => {
    if (!streamRef.current) return;
    const next = !camEnabled;
    streamRef.current.getVideoTracks().forEach((t) => {
      t.enabled = next;
    });
    setCamEnabled(next);
  };

  const toggleMic = () => {
    if (!streamRef.current) return;
    const next = !micEnabled;
    streamRef.current.getAudioTracks().forEach((t) => {
      t.enabled = next;
    });
    setMicEnabled(next);
    if (!next) setMicLevel(0);
  };

  return (
    <div className="card-surface p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-xs font-semibold">
          <Video className="h-4 w-4 text-indigo-500" />
          <span>Camera &amp; Mic Presence</span>
        </div>
        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-medium text-emerald-600 dark:text-emerald-400">
          <ShieldCheck className="h-3 w-3" />
          Not Recorded
        </span>
      </div>

      {errorMsg && (
        <div className="rounded-lg border border-amber-200 dark:border-amber-900 bg-amber-50 dark:bg-amber-950/30 px-3 py-2 text-xs text-amber-800 dark:text-amber-300">
          {errorMsg}
        </div>
      )}

      <div
        className={`relative overflow-hidden rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-950 flex items-center justify-center ${
          compact ? "h-44" : "h-52"
        }`}
      >
        <video
          ref={videoRef}
          autoPlay
          muted
          playsInline
          className={`h-full w-full object-cover scale-x-[-1] ${
            active && camEnabled ? "block" : "hidden"
          }`}
        />
        {(!active || !camEnabled) && (
          <div className="text-center px-4">
            <CameraOff className="h-7 w-7 mx-auto text-slate-500" />
            <p className="mt-2 text-xs text-slate-400">
              {active ? "Camera paused (preview off)" : "Camera & mic preview is off"}
            </p>
          </div>
        )}
      </div>

      {/* Live Mic Level Bar */}
      <div className="space-y-1">
        <div className="flex items-center justify-between text-[11px] text-slate-500">
          <span className="flex items-center gap-1">
            {micEnabled && active ? (
              <Mic className="h-3 w-3 text-emerald-500" />
            ) : (
              <MicOff className="h-3 w-3 text-slate-400" />
            )}
            Mic Input Level {active ? (micEnabled ? "(Live)" : "(Muted)") : "(Off)"}
          </span>
          <span>{active && micEnabled ? `${micLevel}%` : "0%"}</span>
        </div>
        <div className="h-1.5 w-full rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
          <div
            className="h-full bg-emerald-500 transition-all duration-75"
            style={{ width: `${active && micEnabled ? micLevel : 0}%` }}
          />
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {!active ? (
          <button
            type="button"
            onClick={startMedia}
            disabled={starting}
            className="btn-secondary flex-1 py-1.5 text-xs"
          >
            <Camera className="h-3.5 w-3.5" />
            {starting ? "Requesting Access..." : "Enable Camera & Mic"}
          </button>
        ) : (
          <>
            <button
              type="button"
              onClick={toggleCamera}
              className="btn-secondary flex-1 py-1.5 text-xs"
            >
              {camEnabled ? (
                <>
                  <CameraOff className="h-3.5 w-3.5" /> Cam Off
                </>
              ) : (
                <>
                  <Camera className="h-3.5 w-3.5" /> Cam On
                </>
              )}
            </button>
            <button
              type="button"
              onClick={toggleMic}
              className="btn-secondary flex-1 py-1.5 text-xs"
            >
              {micEnabled ? (
                <>
                  <MicOff className="h-3.5 w-3.5" /> Mute
                </>
              ) : (
                <>
                  <Mic className="h-3.5 w-3.5" /> Unmute
                </>
              )}
            </button>
            <button
              type="button"
              onClick={stopMedia}
              className="rounded-lg border border-rose-200 dark:border-rose-900/50 px-3 py-1.5 text-xs font-medium text-rose-600 dark:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-950/30"
            >
              Stop
            </button>
          </>
        )}
      </div>

      <p className="text-[11px] text-slate-500">
        Local browser preview only — no audio or video is recorded, stored, or uploaded.
      </p>
    </div>
  );
}

