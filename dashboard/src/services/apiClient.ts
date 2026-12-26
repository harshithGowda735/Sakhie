import type {
  ApiErrorBody,
  AuthTokenResponse,
  AuthUser,
  ContactType,
  FamilyActivityPage,
  FamilyConversationDetail,
  FamilyConversationsPage,
  FamilyRelationship,
  FamilyReminder,
  FamilyReminderCategory,
  FamilyReminderScheduleType,
  FamilyVoiceMessage,
  HealthStatus,
  HelpRequest,
  InvitationCreateResponse,
  InvitationSummary,
  MemoryPreference,
  PairedRelationship,
  PaymentDecision,
  PaymentRequest,
  PaymentRequestsPage,
  SentMessagesPage,
  TravelActionListResponse,
  TrustedContact
} from "../types/api";

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export interface ClientConfig {
  baseUrl: string;
  userId?: string;
  accessToken?: string;
}

export function getDefaultConfig(): ClientConfig {
  const envUrl = import.meta.env.VITE_API_BASE_URL as string | undefined;
  const envUser = import.meta.env.VITE_DEV_USER_ID as string | undefined;
  return {
    baseUrl: (envUrl && envUrl.trim()) || "http://localhost:8000",
    userId: (envUser && envUser.trim()) || ""
  };
}

export class SakhieWebClient {
  private baseUrl: string;
  private userId: string;
  private accessToken: string;

  constructor(config: ClientConfig) {
    this.baseUrl = config.baseUrl.replace(/\/+$/, "");
    this.userId = (config.userId || "").trim();
    this.accessToken = (config.accessToken || "").trim();
  }

  private headers(extra?: Record<string, string>): Record<string, string> {
    const out: Record<string, string> = { ...(extra || {}) };
    if (this.accessToken) {
      out["Authorization"] = `Bearer ${this.accessToken}`;
    } else if (this.userId) {
      out["X-User-Id"] = this.userId;
    }
    return out;
  }

  private async request<T>(
    path: string,
    init: RequestInit = {},
    timeoutMs = 20000
  ): Promise<T> {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), timeoutMs);
    if (init.signal) {
      init.signal.addEventListener("abort", () => controller.abort(), { once: true });
    }

    try {
      const resp = await fetch(`${this.baseUrl}${path}`, {
        ...init,
        headers: this.headers(init.headers as Record<string, string> | undefined),
        signal: controller.signal
      });

      if (!resp.ok) {
        let code = `http_${resp.status}`;
        let message = `Request failed (${resp.status}).`;
        try {
          const body = (await resp.json()) as ApiErrorBody;
          if (body.error) code = body.error;
          if (body.message) message = body.message;
        } catch {
          // non-JSON body
        }
        throw new ApiError(resp.status, code, message);
      }
      return (await resp.json()) as T;
    } catch (err) {
      if (err instanceof ApiError) throw err;
      if (err instanceof DOMException && err.name === "AbortError") {
        throw new ApiError(504, "timeout", "The request timed out. Please try again.");
      }
      throw new ApiError(
        0,
        "network_error",
        "Could not connect to the Sakhie server. Please check your connection."
      );
    } finally {
      window.clearTimeout(timer);
    }
  }

  async checkHealth(): Promise<HealthStatus> {
    return this.request<HealthStatus>("/health");
  }

  async listRelationships(): Promise<FamilyRelationship[]> {
    const data = await this.request<{ items: FamilyRelationship[] }>(
      "/api/v1/family/relationships"
    );
    return data.items;
  }

  async listSentMessages(limit = 50, offset = 0): Promise<SentMessagesPage> {
    return this.request<SentMessagesPage>(
      `/api/v1/family/messages/sent?limit=${limit}&offset=${offset}`
    );
  }

  async uploadVoiceMessage(
    wavBlob: Blob,
    relationshipId: string,
    idempotencyKey: string
  ): Promise<FamilyVoiceMessage> {
    const form = new FormData();
    form.append("audio", wavBlob, "voice_message.wav");
    form.append("relationship_id", relationshipId);
    form.append("idempotency_key", idempotencyKey);

    return this.request<FamilyVoiceMessage>(
      "/api/v1/family/messages",
      {
        method: "POST",
        body: form
      },
      45000
    );
  }

  async fetchMessageAudioBlob(audioEndpoint: string): Promise<Blob> {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 30000);
    try {
      const resp = await fetch(`${this.baseUrl}${audioEndpoint}`, {
        method: "GET",
        headers: this.headers(),
        signal: controller.signal
      });
      if (!resp.ok) {
        throw new ApiError(resp.status, "audio_unavailable", "Unable to load audio recording.");
      }
      return await resp.blob();
    } catch (err) {
      if (err instanceof ApiError) throw err;
      throw new ApiError(0, "network_error", "Unable to download audio recording.");
    } finally {
      window.clearTimeout(timer);
    }
  }

  async getMemoryPreference(): Promise<MemoryPreference> {
    return this.request<MemoryPreference>("/api/v1/memories/preferences");
  }

  async updateMemoryPreference(memoryEnabled: boolean): Promise<MemoryPreference> {
    return this.request<MemoryPreference>("/api/v1/memories/preferences", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ memory_enabled: memoryEnabled })
    });
  }

  async listConversations(limit = 30, offset = 0): Promise<FamilyConversationsPage> {
    return this.request<FamilyConversationsPage>(
      `/api/v1/family/conversations?limit=${limit}&offset=${offset}`
    );
  }

  async getConversationDetail(sessionId: string): Promise<FamilyConversationDetail> {
    return this.request<FamilyConversationDetail>(
      `/api/v1/family/conversations/${encodeURIComponent(sessionId)}`
    );
  }

  async listActivity(
    limit = 40,
    offset = 0,
    status?: string
  ): Promise<FamilyActivityPage> {
    const qs = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    if (status) qs.set("status", status);
    return this.request<FamilyActivityPage>(`/api/v1/family/activity?${qs.toString()}`);
  }

  async listPaymentRequests(
    limit = 40,
    offset = 0,
    status?: string
  ): Promise<PaymentRequestsPage> {
    const qs = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    if (status) qs.set("status", status);
    return this.request<PaymentRequestsPage>(
      `/api/v1/family/payment-requests?${qs.toString()}`
    );
  }

  async decidePaymentRequest(
    requestId: string,
    decision: PaymentDecision,
    note?: string
  ): Promise<PaymentRequest> {
    return this.request<PaymentRequest>(
      `/api/v1/family/payment-requests/${encodeURIComponent(requestId)}/decision`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ decision, note: note || null })
      }
    );
  }

  async register(payload: {
    name: string;
    email: string;
    password: string;
    role?: "caregiver" | "elderly";
    preferred_language?: string;
  }): Promise<AuthTokenResponse> {
    return this.request<AuthTokenResponse>("/api/v1/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: payload.name,
        email: payload.email,
        password: payload.password,
        role: payload.role || "caregiver",
        preferred_language: payload.preferred_language || "en-IN"
      })
    });
  }

  async login(email: string, password: string): Promise<AuthTokenResponse> {
    return this.request<AuthTokenResponse>("/api/v1/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password })
    });
  }

  async refresh(refreshToken: string): Promise<AuthTokenResponse> {
    return this.request<AuthTokenResponse>("/api/v1/auth/refresh", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken })
    });
  }

  async logout(refreshToken?: string): Promise<void> {
    try {
      await fetch(`${this.baseUrl}/api/v1/auth/logout`, {
        method: "POST",
        headers: this.headers({ "Content-Type": "application/json" }),
        body: JSON.stringify({ refresh_token: refreshToken || null })
      });
    } catch {
      // Clear local session regardless of network outcome.
    }
  }

  async me(): Promise<AuthUser> {
    return this.request<AuthUser>("/api/v1/auth/me");
  }

  async createInvitation(
    relationshipLabel = "son"
  ): Promise<InvitationCreateResponse> {
    return this.request<InvitationCreateResponse>("/api/v1/pairing/invitations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ relationship_label: relationshipLabel })
    });
  }

  async listInvitations(): Promise<InvitationSummary[]> {
    const data = await this.request<{ items: InvitationSummary[] }>(
      "/api/v1/pairing/invitations"
    );
    return data.items;
  }

  async cancelInvitation(invitationId: string): Promise<InvitationSummary> {
    return this.request<InvitationSummary>(
      `/api/v1/pairing/invitations/${encodeURIComponent(invitationId)}/cancel`,
      { method: "POST" }
    );
  }

  async listPairedRelationships(): Promise<PairedRelationship[]> {
    const data = await this.request<{ items: PairedRelationship[] }>(
      "/api/v1/pairing/relationships"
    );
    return data.items;
  }

  async listFamilyReminders(): Promise<FamilyReminder[]> {
    const data = await this.request<{ items: FamilyReminder[] }>(
      "/api/v1/family-reminders"
    );
    return data.items;
  }

  async createFamilyReminder(payload: {
    relationship_id: string;
    title: string;
    category: FamilyReminderCategory;
    spoken_message: string;
    schedule_type: FamilyReminderScheduleType;
    scheduled_local_time: string;
    timezone: string;
    recurrence_days?: number[];
    start_date: string;
  }): Promise<FamilyReminder> {
    return this.request<FamilyReminder>("/api/v1/family-reminders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
  }

  async pauseFamilyReminder(id: string): Promise<FamilyReminder> {
    return this.request<FamilyReminder>(
      `/api/v1/family-reminders/${encodeURIComponent(id)}/pause`,
      { method: "POST" }
    );
  }

  async resumeFamilyReminder(id: string): Promise<FamilyReminder> {
    return this.request<FamilyReminder>(
      `/api/v1/family-reminders/${encodeURIComponent(id)}/resume`,
      { method: "POST" }
    );
  }

  async cancelFamilyReminder(id: string): Promise<FamilyReminder> {
    return this.request<FamilyReminder>(
      `/api/v1/family-reminders/${encodeURIComponent(id)}/cancel`,
      { method: "POST" }
    );
  }

  async listTrustedContacts(): Promise<TrustedContact[]> {
    const data = await this.request<{ items: TrustedContact[] }>(
      "/api/v1/trusted-contacts"
    );
    return data.items;
  }

  async createTrustedContact(payload: {
    relationship_id: string;
    contact_name: string;
    relationship_label: string;
    phone_number: string;
    priority: number;
    contact_type: ContactType;
  }): Promise<TrustedContact> {
    return this.request<TrustedContact>("/api/v1/trusted-contacts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
  }

  async deleteTrustedContact(id: string): Promise<void> {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 20000);
    try {
      const resp = await fetch(
        `${this.baseUrl}/api/v1/trusted-contacts/${encodeURIComponent(id)}`,
        {
          method: "DELETE",
          headers: this.headers(),
          signal: controller.signal
        }
      );
      if (!resp.ok) {
        let code = `http_${resp.status}`;
        let message = `Request failed (${resp.status}).`;
        try {
          const body = (await resp.json()) as ApiErrorBody;
          if (body.error) code = body.error;
          if (body.message) message = body.message;
        } catch {
          // non-JSON body
        }
        throw new ApiError(resp.status, code, message);
      }
    } catch (err) {
      if (err instanceof ApiError) throw err;
      throw new ApiError(
        0,
        "network_error",
        "Could not delete trusted contact. Please check your connection."
      );
    } finally {
      window.clearTimeout(timer);
    }
  }

  async listFamilySafetyEvents(): Promise<HelpRequest[]> {
    const data = await this.request<{ items: HelpRequest[] }>(
      "/api/v1/family/safety-events"
    );
    return data.items;
  }

  async listFamilyTravelActions(
    limit = 30,
    offset = 0
  ): Promise<TravelActionListResponse> {
    return this.request<TravelActionListResponse>(
      `/api/v1/family/travel-actions?limit=${limit}&offset=${offset}`
    );
  }
}
