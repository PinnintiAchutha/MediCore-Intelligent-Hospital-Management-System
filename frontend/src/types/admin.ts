import type { User, UserRole } from "./index";

// ---------------------------------------------------------------------------
// Auth, Sessions & RBAC Policies
// ---------------------------------------------------------------------------

export interface LoginPayload {
  email: string;
  password: string;
  mfa_code?: string;
}

export interface LoginResponse {
  user: User;
  access: string;
  refresh: string;
}

export interface RegisterPayload {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
  phone?: string;
  hospital?: string | null;
}

export interface RegisterResponse {
  user: User;
  access: string;
  refresh: string;
}

export interface ChangePasswordPayload {
  current_password: string;
  new_password: string;
}

export interface MFAActionPayload {
  action: "generate" | "verify" | "disable";
  code?: string;
}

export interface MFASetupResponse {
  secret_hex?: string;
  current_sample_code?: string;
  mfa_enabled?: boolean;
  detail: string;
}

export interface AdminCreateUserPayload {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
  role: UserRole;
  hospital?: string | null;
  phone?: string;
  employee_id?: string;
  is_active?: boolean;
}

export interface UserSession {
  id: string;
  jti: string;
  ip_address: string | null;
  user_agent: string;
  last_activity_at: string;
  revoked_at: string | null;
  created_at: string;
}

export interface RolePermissionPolicy {
  id: string;
  role: UserRole;
  module_name: string;
  can_view: boolean;
  can_create: boolean;
  can_update: boolean;
  can_delete: boolean;
}

// ---------------------------------------------------------------------------
// Hospitals, Departments & System Configurations
// ---------------------------------------------------------------------------

export interface Hospital {
  id: string;
  code: string;
  name: string;
  license_number: string;
  hospital_type: string;
  address: string;
  city: string;
  state: string;
  country: string;
  postal_code: string;
  phone: string;
  email: string;
  website: string;
  bed_capacity: number;
  icu_capacity: number;
  emergency_24x7: boolean;
  accreditation: string;
  timezone: string;
  department_count: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface HospitalCreatePayload {
  code: string;
  name: string;
  license_number?: string;
  hospital_type: string;
  address?: string;
  city?: string;
  state?: string;
  country?: string;
  postal_code?: string;
  phone?: string;
  email?: string;
  website?: string;
  bed_capacity?: number;
  icu_capacity?: number;
  emergency_24x7?: boolean;
  accreditation?: string;
  timezone?: string;
}

export interface HospitalOverview {
  hospital_id: string;
  code: string;
  name: string;
  bed_capacity: number;
  icu_capacity: number;
  departments: number;
}

export interface Department {
  id: string;
  hospital: string;
  hospital_name?: string;
  code: string;
  name: string;
  department_type: string;
  head_name: string;
  floor: string;
  phone_extension: string;
  annual_budget: string | number | null;
  description: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface DepartmentCreatePayload {
  code: string;
  name: string;
  department_type: string;
  head_name?: string;
  floor?: string;
  phone_extension?: string;
  annual_budget?: string | number | null;
  description?: string;
}

export interface SystemConfiguration {
  id: string;
  hospital: string | null;
  key: string;
  value_json: Record<string, unknown>;
  category: string;
  is_sensitive: boolean;
  description: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface SystemConfigurationCreatePayload {
  hospital?: string | null;
  key: string;
  value_json: Record<string, unknown>;
  category: string;
  is_sensitive?: boolean;
  description?: string;
}

// ---------------------------------------------------------------------------
// Notifications & Templates
// ---------------------------------------------------------------------------

export interface Notification {
  id: string;
  hospital: string;
  hospital_name?: string;
  recipient: string;
  recipient_email?: string;
  recipient_name: string;
  title: string;
  message: string;
  category: string;
  priority: "LOW" | "NORMAL" | "HIGH" | "URGENT" | string;
  is_read: boolean;
  read_at: string | null;
  action_url: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface NotificationTemplate {
  id: string;
  hospital: string;
  hospital_name?: string;
  code: string;
  channel: "IN_APP" | "EMAIL" | "SMS" | string;
  subject_template: string;
  body_template: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface NotificationTemplateCreatePayload {
  code: string;
  channel: string;
  subject_template: string;
  body_template: string;
}

// ---------------------------------------------------------------------------
// Audit Logs & Security Alerts
// ---------------------------------------------------------------------------

export interface AuditLog {
  id: string;
  hospital: string | null;
  actor: string | null;
  actor_email: string | null;
  action: string;
  resource_type: string;
  resource_id: string;
  method: string;
  path: string;
  status_code: number | null;
  ip_address: string | null;
  user_agent: string;
  changes_json: Record<string, unknown>;
  timestamp: string;
}

export interface SecurityAlert {
  id: string;
  hospital: string | null;
  alert_type: string;
  severity: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL" | string;
  source_ip: string | null;
  user: string | null;
  user_email: string | null;
  description: string;
  is_resolved: boolean;
  resolved_by: string | null;
  resolved_at: string | null;
  detected_at: string;
}

export interface SecurityAlertSummary {
  total_alerts: number;
  unresolved_alerts: number;
  by_severity: Record<string, number>;
  recent_failed_logins: number;
}

// ---------------------------------------------------------------------------
// Analytics Snapshots & AI Forecast Runs
// ---------------------------------------------------------------------------

export interface ReportSnapshot {
  id: string;
  hospital: string;
  hospital_name?: string;
  report_type: string;
  title: string;
  parameters_json: Record<string, unknown>;
  summary_json: Record<string, unknown>;
  generated_by: string | null;
  generated_by_name: string;
  generated_at: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ReportSnapshotCreatePayload {
  hospital?: string;
  report_type: string;
  title: string;
  parameters_json?: Record<string, unknown>;
  summary_json?: Record<string, unknown>;
}

export interface AIForecastRun {
  id: string;
  hospital: string;
  hospital_name?: string;
  model_name: string;
  input_summary_json: Record<string, unknown>;
  prediction_output_json: Record<string, unknown>;
  accuracy_metrics_json: Record<string, unknown>;
  created_by: string | null;
  created_by_name: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}
