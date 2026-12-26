import { describe, expect, it } from "vitest";
import { encodePcmToWav, formatDuration, mergeFloat32Chunks } from "../services/wavRecorder";

describe("wavRecorder", () => {
  it("encodes Float32 PCM samples into a valid RIFF/WAVE blob", async () => {
    const samples = new Float32Array(16000);
    samples[0] = 0.5;
    samples[1] = -0.5;
    const blob = encodePcmToWav(samples, 16000);

    expect(blob.type).toBe("audio/wav");
    expect(blob.size).toBe(44 + samples.length * 2);

    const bytes = new Uint8Array(
      await new Promise<ArrayBuffer>((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result as ArrayBuffer);
        reader.onerror = () => reject(reader.error);
        reader.readAsArrayBuffer(blob);
      })
    );
    const ascii = (start: number, len: number) =>
      String.fromCharCode(...bytes.slice(start, start + len));
    expect(ascii(0, 4)).toBe("RIFF");
    expect(ascii(8, 4)).toBe("WAVE");
    expect(ascii(12, 4)).toBe("fmt ");
    expect(ascii(36, 4)).toBe("data");
  });

  it("merges Float32 chunks accurately", () => {
    const merged = mergeFloat32Chunks([
      new Float32Array([0.1, 0.2]),
      new Float32Array([0.3])
    ]);
    expect(Array.from(merged).map((n) => Number(n.toFixed(1)))).toEqual([0.1, 0.2, 0.3]);
  });

  it("formats recording durations cleanly", () => {
    expect(formatDuration(0)).toBe("0:00");
    expect(formatDuration(75.8)).toBe("1:15");
  });
});
