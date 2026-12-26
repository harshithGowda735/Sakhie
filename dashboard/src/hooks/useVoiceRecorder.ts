import { useCallback, useEffect, useRef, useState } from "react";
import { encodePcmToWav, mergeFloat32Chunks } from "../services/wavRecorder";

export type RecorderState = "idle" | "requesting" | "recording" | "preview" | "error";

const MAX_RECORDING_SECONDS = 120;

export function useVoiceRecorder() {
  const [state, setState] = useState<RecorderState>("idle");
  const [durationSeconds, setDurationSeconds] = useState(0);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const streamRef = useRef<MediaStream | null>(null);
  const ctxRef = useRef<AudioContext | null>(null);
  const processorRef = useRef<ScriptProcessorNode | null>(null);
  const chunksRef = useRef<Float32Array[]>([]);
  const sampleRateRef = useRef<number>(16000);
  const timerRef = useRef<number | null>(null);
  const startedAtRef = useRef<number>(0);
  const activeRef = useRef<boolean>(false);

  const releaseMedia = useCallback(() => {
    if (timerRef.current !== null) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (processorRef.current) {
      processorRef.current.disconnect();
      processorRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    if (ctxRef.current) {
      ctxRef.current.close().catch(() => {});
      ctxRef.current = null;
    }
    activeRef.current = false;
  }, []);

  const stopRecording = useCallback(() => {
    if (!activeRef.current) return;
    const elapsed = (Date.now() - startedAtRef.current) / 1000;
    const sampleRate = sampleRateRef.current;
    const collected = chunksRef.current;
    chunksRef.current = [];
    releaseMedia();

    const merged = mergeFloat32Chunks(collected);
    if (merged.length === 0 || elapsed < 0.4) {
      setError("The recording was too short. Please try speaking for a second or more.");
      setState("error");
      return;
    }

    const wav = encodePcmToWav(merged, sampleRate);
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    const url = URL.createObjectURL(wav);
    setAudioBlob(wav);
    setPreviewUrl(url);
    setDurationSeconds(elapsed);
    setError(null);
    setState("preview");
  }, [previewUrl, releaseMedia]);

  const startRecording = useCallback(async () => {
    if (activeRef.current || state === "requesting") return;
    setError(null);

    if (
      typeof navigator === "undefined" ||
      !navigator.mediaDevices ||
      !navigator.mediaDevices.getUserMedia
    ) {
      setError("Your browser does not support microphone recording.");
      setState("error");
      return;
    }

    setState("requesting");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const AudioCtx =
        window.AudioContext ||
        (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      const ctx = new AudioCtx();
      const source = ctx.createMediaStreamSource(stream);
      const processor = ctx.createScriptProcessor(4096, 1, 1);

      sampleRateRef.current = ctx.sampleRate;
      chunksRef.current = [];
      processor.onaudioprocess = (event) => {
        if (!activeRef.current) return;
        const input = event.inputBuffer.getChannelData(0);
        chunksRef.current.push(new Float32Array(input));
      };

      source.connect(processor);
      processor.connect(ctx.destination);

      streamRef.current = stream;
      ctxRef.current = ctx;
      processorRef.current = processor;
      activeRef.current = true;
      startedAtRef.current = Date.now();
      setDurationSeconds(0);
      setState("recording");

      timerRef.current = window.setInterval(() => {
        const secs = (Date.now() - startedAtRef.current) / 1000;
        setDurationSeconds(secs);
        if (secs >= MAX_RECORDING_SECONDS) {
          stopRecording();
        }
      }, 250);
    } catch {
      releaseMedia();
      setError(
        "Microphone access was denied or unavailable. Please allow the microphone in your browser settings."
      );
      setState("error");
    }
  }, [releaseMedia, state, stopRecording]);

  const discard = useCallback(() => {
    releaseMedia();
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setAudioBlob(null);
    setPreviewUrl(null);
    setDurationSeconds(0);
    setError(null);
    setState("idle");
  }, [previewUrl, releaseMedia]);

  useEffect(() => {
    return () => {
      releaseMedia();
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl, releaseMedia]);

  return {
    state,
    durationSeconds,
    audioBlob,
    previewUrl,
    error,
    startRecording,
    stopRecording,
    discard
  };
}
