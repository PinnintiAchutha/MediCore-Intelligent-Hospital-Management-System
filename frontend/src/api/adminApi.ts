import { api } from "./client";
import type {
  AIForecastRun,
  AuditLog,
  DashboardResponse,
  Department,
  DepartmentCreatePayload,
  Hospital,
  HospitalCreatePayload,
  HospitalOverview,
  ListQueryParams,
  Notification,
  NotificationTemplate,
  NotificationTemplateCreatePayload,
  PaginatedResponse,
  ReportSnapshot,
  ReportSnapshotCreatePayload,
  SecurityAlert,
  SecurityAlertSummary,
  SystemConfiguration,
  SystemConfigurationCreatePayload,
} from "../types";

export const adminApi = {
  // Hospitals
  listHospitals: async (params?: ListQueryParams): Promise<PaginatedResponse<Hospital>> => {
    const res = await api.get<PaginatedResponse<Hospital>>("/hospitals/hospitals/", { params });
    return res.data;
  },
  getHospital: async (id: string): Promise<Hospital> => {
    const res = await api.get<Hospital>(`/hospitals/hospitals/${id}/`);
    return res.data;
  },
  createHospital: async (payload: HospitalCreatePayload): Promise<Hospital> => {
    const res = await api.post<Hospital>("/hospitals/hospitals/", payload);
    return res.data;
  },
  updateHospital: async (
    id: string,
    payload: Partial<HospitalCreatePayload>
  ): Promise<Hospital> => {
    const res = await api.patch<Hospital>(`/hospitals/hospitals/${id}/`, payload);
    return res.data;
  },
  deleteHospital: async (id: string): Promise<void> => {
    await api.delete(`/hospitals/hospitals/${id}/`);
  },
  getHospitalOverview: async (id: string): Promise<HospitalOverview> => {
    const res = await api.get<HospitalOverview>(`/hospitals/hospitals/${id}/overview/`);
    return res.data;
  },

  // Departments
  listDepartments: async (params?: ListQueryParams): Promise<PaginatedResponse<Department>> => {
    const res = await api.get<PaginatedResponse<Department>>("/hospitals/departments/", { params });
    return res.data;
  },
  createDepartment: async (payload: DepartmentCreatePayload): Promise<Department> => {
    const res = await api.post<Department>("/hospitals/departments/", payload);
    return res.data;
  },
  updateDepartment: async (
    id: string,
    payload: Partial<DepartmentCreatePayload>
  ): Promise<Department> => {
    const res = await api.patch<Department>(`/hospitals/departments/${id}/`, payload);
    return res.data;
  },
  deleteDepartment: async (id: string): Promise<void> => {
    await api.delete(`/hospitals/departments/${id}/`);
  },

  // System Configurations
  listConfigurations: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<SystemConfiguration>> => {
    const res = await api.get<PaginatedResponse<SystemConfiguration>>(
      "/hospitals/configurations/",
      { params }
    );
    return res.data;
  },
  createConfiguration: async (
    payload: SystemConfigurationCreatePayload
  ): Promise<SystemConfiguration> => {
    const res = await api.post<SystemConfiguration>("/hospitals/configurations/", payload);
    return res.data;
  },
  updateConfiguration: async (
    id: string,
    payload: Partial<SystemConfigurationCreatePayload>
  ): Promise<SystemConfiguration> => {
    const res = await api.patch<SystemConfiguration>(`/hospitals/configurations/${id}/`, payload);
    return res.data;
  },
  deleteConfiguration: async (id: string): Promise<void> => {
    await api.delete(`/hospitals/configurations/${id}/`);
  },

  // Notifications
  listNotifications: async (params?: ListQueryParams): Promise<PaginatedResponse<Notification>> => {
    const res = await api.get<PaginatedResponse<Notification>>("/notifications/", { params });
    return res.data;
  },
  markNotificationRead: async (id: string): Promise<Notification> => {
    const res = await api.post<Notification>(`/notifications/${id}/mark_read/`);
    return res.data;
  },
  markAllNotificationsRead: async (): Promise<{ updated: number }> => {
    const res = await api.post<{ updated: number }>("/notifications/mark_all_read/");
    return res.data;
  },
  getUnreadNotificationCount: async (): Promise<{ unread_count: number }> => {
    const res = await api.get<{ unread_count: number }>("/notifications/unread_count/");
    return res.data;
  },
  listNotificationTemplates: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<NotificationTemplate>> => {
    const res = await api.get<PaginatedResponse<NotificationTemplate>>(
      "/notifications/templates/",
      { params }
    );
    return res.data;
  },
  createNotificationTemplate: async (
    payload: NotificationTemplateCreatePayload
  ): Promise<NotificationTemplate> => {
    const res = await api.post<NotificationTemplate>("/notifications/templates/", payload);
    return res.data;
  },
  updateNotificationTemplate: async (
    id: string,
    payload: Partial<NotificationTemplateCreatePayload>
  ): Promise<NotificationTemplate> => {
    const res = await api.patch<NotificationTemplate>(`/notifications/templates/${id}/`, payload);
    return res.data;
  },
  deleteNotificationTemplate: async (id: string): Promise<void> => {
    await api.delete(`/notifications/templates/${id}/`);
  },

  // Audit & Security Alerts
  listAuditLogs: async (params?: ListQueryParams): Promise<PaginatedResponse<AuditLog>> => {
    const res = await api.get<PaginatedResponse<AuditLog>>("/audit/logs/", { params });
    return res.data;
  },
  listSecurityAlerts: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<SecurityAlert>> => {
    const res = await api.get<PaginatedResponse<SecurityAlert>>("/audit/security-alerts/", {
      params,
    });
    return res.data;
  },
  resolveSecurityAlert: async (id: string): Promise<SecurityAlert> => {
    const res = await api.post<SecurityAlert>(`/audit/security-alerts/${id}/resolve/`);
    return res.data;
  },
  getSecurityAlertSummary: async (): Promise<SecurityAlertSummary> => {
    const res = await api.get<SecurityAlertSummary>("/audit/security-alerts/summary/");
    return res.data;
  },

  // Analytics & Reports
  getDashboard: async (hospitalId?: string): Promise<DashboardResponse> => {
    const res = await api.get<DashboardResponse>("/analytics/dashboard/", {
      params: hospitalId ? { hospital: hospitalId } : undefined,
    });
    return res.data;
  },
  downloadCsvReport: async (
    reportType: "financial" | "clinical" | "inventory",
    hospitalId?: string
  ): Promise<Blob> => {
    const res = await api.get<Blob>("/analytics/export-csv/", {
      params: {
        report_type: reportType,
        ...(hospitalId ? { hospital: hospitalId } : {}),
      },
      responseType: "blob",
    });
    return res.data;
  },
  listReportSnapshots: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<ReportSnapshot>> => {
    const res = await api.get<PaginatedResponse<ReportSnapshot>>("/analytics/reports/", { params });
    return res.data;
  },
  createReportSnapshot: async (payload: ReportSnapshotCreatePayload): Promise<ReportSnapshot> => {
    const res = await api.post<ReportSnapshot>("/analytics/reports/", payload);
    return res.data;
  },
  listAIForecastRuns: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<AIForecastRun>> => {
    const res = await api.get<PaginatedResponse<AIForecastRun>>("/analytics/ai-runs/", { params });
    return res.data;
  },
};
