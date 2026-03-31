import { ReactNode } from "react";

export interface ApiError {
  error: {
    code: string;
    message: string;
    timestamp: string;
  };
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface User {
  id: number;
  username: string;
  last_login: string | null;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  username: string;
  message: string;
}

export interface AuthState {
  isAuthenticated: boolean;
  user: User | null;
  isLoading: boolean;
}

export type NotificationType = "success" | "info" | "warning" | "error";

export interface Notification {
  id: string;
  type: NotificationType;
  message: string;
  timestamp: number;
}

export type ThemeMode = "light" | "dark";

export interface Column<T> {
  key: keyof T | string;
  label: string;
  render?: (row: T) => ReactNode;
  width?: string | number;
}

export interface PaginationState {
  page: number;
  pageSize: number;
}

export const STATUS_COLORS: Record<string, "warning" | "info" | "default" | "success" | "error"> = {
  pending: "warning",
  confirmed: "info",
  processing: "default",
  processed: "success",
  completed: "success",
  failed: "error",
  generating: "default",
};

export const STATUS_LABELS: Record<string, string> = {
  pending: "대기중",
  confirmed: "확인됨",
  processing: "처리중",
  processed: "처리완료",
  completed: "완료",
  failed: "실패",
  generating: "생성중",
};

export const SOURCE_TYPE_LABELS: Record<string, string> = {
  auto_sns: "SNS 자동",
  auto_trend: "트렌드 자동",
  manual_url: "URL 수동",
  scenario: "시나리오",
};

export const PLATFORM_LABELS: Record<string, string> = {
  naver: "네이버 블로그",
  tistory: "티스토리",
};

// Collection types
export interface CollectedData {
  id: number;
  source_type: string;
  source_url: string | null;
  summary: string | null;
  status: string;
  created_at: string;
}

export interface CollectedDataDetail extends CollectedData {
  raw_content: string;
}

export interface CollectURLRequest {
  url: string;
}

export interface TrendCollectionRequest {
  source: "google" | "naver";
}

export interface ScenarioRequest {
  keyword: string;
  context?: string;
}

export interface TrendCollectionResponse {
  collected_count: number;
  skipped_count: number;
  items: CollectedData[];
}

export interface SNSCollectionResponse {
  collected_count: number;
  sources_processed: number;
  errors: string[];
}

// Processing types
export interface ProcessedData {
  id: number;
  collected_data_id: number;
  draft_content_preview: string;
  processing_mode: string;
  status: string;
  created_at: string;
}

export interface ProcessedDataDetail extends Omit<ProcessedData, "draft_content_preview"> {
  draft_content: string;
  source: {
    id: number;
    source_type: string;
    source_url: string | null;
    summary: string | null;
    status: string;
  } | null;
}

export interface ManualProcessRequest {
  collected_ids: number[];
  mode: "merge" | "individual";
}

export interface ManualProcessResponse {
  processed: ProcessedData[];
  processed_count: number;
  failed_count: number;
  errors: string[];
}

export interface UpdateDraftRequest {
  draft_content: string;
}

// Output types
export interface FinalOutput {
  id: number;
  processed_data_id: number;
  platform: string;
  format: string;
  content_preview: string;
  status: string;
  created_at: string;
}

export interface FinalOutputDetail extends Omit<FinalOutput, "content_preview"> {
  final_content: string;
  source: {
    id: number;
    draft_content_preview: string;
    processing_mode: string;
    status: string;
    collected_data_id: number;
  } | null;
}

export interface GenerateOutputRequest {
  processed_id: number;
  platform: "naver" | "tistory";
}

// Dashboard types
export interface DashboardStats {
  stage_counts: StageCounts;
  today_counts: TodayCounts;
  weekly_trend: DailyCount[];
  recent_activity: ActivityItem[];
  schedules: ScheduleStatus[];
}

export interface StageCounts {
  collection: Record<string, number>;
  processing: Record<string, number>;
  output: Record<string, number>;
}

export interface TodayCounts {
  collected: number;
  processed: number;
  output: number;
}

export interface DailyCount {
  date: string;
  collected: number;
  processed: number;
  output: number;
}

export interface ActivityItem {
  type: string;
  description: string;
  status: string;
  created_at: string;
}

export interface ScheduleStatus {
  id: number;
  task_type: string;
  cron_expression: string;
  enabled: boolean;
  last_run: string | null;
}

// Settings types
export interface Setting {
  key: string;
  value: string;
  updated_at: string;
}

export interface SNSSourceConfig {
  platform: string;
  account_url: string;
  enabled: boolean;
}

// Schedule config types
export interface ScheduleConfig {
  id: number;
  task_type: string;
  cron_expression: string;
  enabled: boolean;
  last_run: string | null;
  created_at: string;
}

// Prompt types
export interface PromptTemplate {
  id: number;
  name: string;
  template_text: string;
  category: string;
  created_at: string;
  updated_at: string;
}

export interface PromptCreateRequest {
  name: string;
  template_text: string;
  category: string;
}

export interface PromptUpdateRequest {
  name?: string;
  template_text?: string;
  category?: string;
}

export const SEED_TEMPLATES = [
  "summarize_url",
  "generate_scenario",
  "generate_draft",
  "select_top_content",
  "format_naver",
  "format_tistory",
];

export const TASK_TYPE_LABELS: Record<string, string> = {
  auto_collection_sns: "SNS 자동 수집",
  auto_collection_trend: "트렌드 자동 수집",
  auto_processing: "자동 가공",
};
