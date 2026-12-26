export type VoiceMessageStatus = "sent" | "delivered" | "played";

export interface FamilyRelationship {
  id: string;
  elderly_user_id: string;
  elderly_name: string;
  caregiver_user_id: string;
  caregiver_name: string;
  relationship_label: string;
  is_primary_contact: boolean;
}

export interface FamilyVoiceMessage {
  id: string;
  relationship_id: string;
  sender_user_id: string;
  recipient_user_id: string;
  content_type: string;
  file_size_bytes: number;
  duration_seconds: number | null;
  status: VoiceMessageStatus;
  audio_endpoint: string;
  created_at: string;
  delivered_at: string | null;
  played_at: string | null;
}

export interface SentMessagesPage {
  items: FamilyVoiceMessage[];
  total: number;
  unplayed_count: number;
  played_count: number;
  limit: number;
  offset: number;
}

export interface HealthStatus {
  status: string;
  app_name: string;
  environment: string;
  mock_mode: boolean;
  database: string;
}

export interface MemoryPreference {
  user_id: string;
  memory_enabled: boolean;
  updated_at: string;
}

export interface ApiErrorBody {
  error?: string;
  message?: string;
}

export type ActivitySource = "mother" | "son" | "sakhie";
export type ActivityStatus =
  | "requested"
  | "accepted"
  | "completed"
  | "failed"
  | "awaiting_approval"
  | "rejected"
  | "cancelled";

export type PaymentRequestStatus =
  | "pending_review"
  | "approved_for_future"
  | "rejected"
  | "cancelled";

export type PaymentDecision = "approved_for_future" | "rejected" | "cancelled";

export interface FamilyConversationSummary {
  id: string;
  elderly_user_id: string;
  elderly_name: string;
  language_code: string;
  status: string;
  is_mock: boolean;
  message_count: number;
  latest_text: string | null;
  audio_retained: boolean;
  started_at: string;
  last_activity_at: string;
  ended_at: string | null;
}

export interface FamilyConversationMessage {
  id: string;
  role: string | null;
  event_type: string;
  text: string;
  language_code: string;
  is_mock: boolean;
  audio_retained: boolean;
  created_at: string;
}

export interface FamilyActivityEvent {
  id: string;
  relationship_id: string;
  elderly_user_id: string;
  session_id: string | null;
  event_id: string | null;
  action_type: string;
  source: ActivitySource;
  status: ActivityStatus;
  summary_text: string;
  user_utterance: string | null;
  understood_intent: string | null;
  created_at: string;
}

export interface FamilyConversationDetail {
  id: string;
  elderly_user_id: string;
  elderly_name: string;
  language_code: string;
  status: string;
  is_mock: boolean;
  audio_retained: boolean;
  audio_note: string;
  started_at: string;
  last_activity_at: string;
  ended_at: string | null;
  messages: FamilyConversationMessage[];
  activities: FamilyActivityEvent[];
}

export interface FamilyConversationsPage {
  items: FamilyConversationSummary[];
  total: number;
  limit: number;
  offset: number;
}

export interface FamilyActivityPage {
  items: FamilyActivityEvent[];
  total: number;
  limit: number;
  offset: number;
}

export interface PaymentRequest {
  id: string;
  relationship_id: string;
  elderly_user_id: string;
  session_id: string | null;
  activity_event_id: string | null;
  source_utterance: string;
  payee_or_description: string;
  amount_text: string | null;
  status: PaymentRequestStatus;
  reviewed_by_user_id: string | null;
  reviewed_at: string | null;
  decision_note: string | null;
  execution_note: string | null;
  payment_executed: boolean;
  created_at: string;
  updated_at: string;
}

export interface PaymentRequestsPage {
  items: PaymentRequest[];
  total: number;
  pending_count: number;
  limit: number;
  offset: number;
}

export interface AuthUser {
  id: string;
  name: string;
  email: string | null;
  role: "elderly" | "caregiver" | string;
  preferred_language: string;
}

export interface AuthTokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_at: string;
  user: AuthUser;
}

export type InvitationStatus =
  | "pending"
  | "accepted"
  | "rejected"
  | "expired"
  | "cancelled";

export interface InvitationCreateResponse {
  id: string;
  status: InvitationStatus;
  relationship_label: string;
  qr_payload: string;
  raw_token: string;
  expires_at: string;
  created_at: string;
}

export interface InvitationSummary {
  id: string;
  status: InvitationStatus;
  relationship_label: string;
  expires_at: string;
  relationship_id: string | null;
  created_at: string;
  resolved_at: string | null;
}

export interface ConsentState {
  relationship_id: string;
  relationship_status: string;
  share_conversation_transcripts: boolean;
  share_activity_history: boolean;
  share_voice_message_status: boolean;
  share_payment_requests: boolean;
  share_medicine_reminders?: boolean;
  granted_at: string;
  updated_at: string;
}

export interface PairedRelationship {
  id: string;
  elderly_user_id: string;
  elderly_name: string;
  caregiver_user_id: string;
  caregiver_name: string;
  relationship_label: string;
  status: string;
  accepted_at: string | null;
  revoked_at: string | null;
  consents: ConsentState | null;
}

export type FamilyReminderCategory = "meal" | "medicine" | "activity" | "custom";
export type FamilyReminderScheduleType = "daily" | "weekdays" | "once";
export type FamilyReminderStatus = "active" | "paused" | "cancelled";

export interface FamilyReminderOccurrence {
  id: string;
  reminder_id: string;
  reminder_version: number;
  scheduled_at_utc: string;
  local_timezone: string;
  spoken_message_snapshot: string;
  status: string;
  synced_at: string | null;
  notification_displayed_at: string | null;
  speech_started_at: string | null;
  speech_completed_at: string | null;
  acknowledged_at: string | null;
  error_message: string | null;
}

export interface FamilyReminder {
  id: string;
  relationship_id: string;
  title: string;
  category: FamilyReminderCategory;
  spoken_message: string;
  schedule_type: FamilyReminderScheduleType;
  scheduled_local_time: string;
  timezone: string;
  recurrence_days: string | null;
  start_date: string;
  end_date: string | null;
  status: FamilyReminderStatus;
  version: number;
  created_at: string;
  updated_at: string;
  upcoming_occurrences: FamilyReminderOccurrence[];
}

export type ContactType = "family" | "neighbor" | "doctor" | "caregiver" | "other";

export interface TrustedContact {
  id: string;
  relationship_id: string;
  contact_name: string;
  relationship_label: string;
  phone_number: string;
  priority: number;
  contact_type: ContactType;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface EmergencyEvent {
  id: string;
  help_request_id: string;
  event_type: string;
  details: string | null;
  created_at: string;
}

export interface HelpRequest {
  id: string;
  intent: string;
  is_urgent: boolean;
  status: string;
  source_utterance: string;
  selected_contact_id: string | null;
  alert_delivery_status: string;
  confirmed_at: string | null;
  cancelled_at: string | null;
  created_at: string;
  updated_at: string;
  events: EmergencyEvent[];
}

export interface TravelAction {
  id: string;
  action_type: string;
  status: string;
  source_utterance: string;
  pickup_location: string | null;
  destination: string;
  provider: string;
  vehicle_category: string;
  fare_source: string;
  estimated_fare: number | null;
  quoted_fare: number | null;
  currency: string;
  estimated_duration_minutes: number | null;
  distance_km: number | null;
  quote_expires_at: string | null;
  provider_booking_id: string | null;
  confirmation_timestamp: string | null;
  booking_timestamp: string | null;
  error_code: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface TravelActionListResponse {
  items: TravelAction[];
  total: number;
  limit: number;
  offset: number;
}
