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
