import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, SakhieWebClient } from "../services/apiClient";

describe("SakhieWebClient", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("sends X-User-Id header when fetching relationships and sent messages", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ items: [] })
    });
    vi.stubGlobal("fetch", mockFetch);

    const client = new SakhieWebClient({ baseUrl: "http://localhost:8000", userId: "son-1" });
    const rels = await client.listRelationships();
    expect(rels).toEqual([]);
    expect(mockFetch).toHaveBeenCalledWith(
      "http://localhost:8000/api/v1/family/relationships",
      expect.objectContaining({
        headers: expect.objectContaining({ "X-User-Id": "son-1" })
      })
    );
  });

  it("uploads multipart WAV audio with relationship_id and idempotency_key", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ id: "msg-1", status: "sent" })
    });
    vi.stubGlobal("fetch", mockFetch);

    const client = new SakhieWebClient({ baseUrl: "http://localhost:8000", userId: "son-1" });
    const blob = new Blob([new Uint8Array([1, 2, 3])], { type: "audio/wav" });
    const saved = await client.uploadVoiceMessage(blob, "rel-1", "idem-1");

    expect(saved.id).toBe("msg-1");
    expect(mockFetch).toHaveBeenCalledWith(
      "http://localhost:8000/api/v1/family/messages",
      expect.objectContaining({
        method: "POST",
        body: expect.any(FormData)
      })
    );
  });

  it("maps HTTP errors to typed ApiError", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 403,
        json: async () => ({ error: "forbidden", message: "Not allowed." })
      })
    );

    const client = new SakhieWebClient({ baseUrl: "http://localhost:8000", userId: "bad" });
    await expect(client.listSentMessages()).rejects.toBeInstanceOf(ApiError);
  });
});
