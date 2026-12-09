import { api } from "./client";
import type {
  AdminCreateUserPayload,
  ChangePasswordPayload,
  ListQueryParams,
  LoginPayload,
  LoginResponse,
  MFAActionPayload,
  MFASetupResponse,
  PaginatedResponse,
  RegisterPayload,
  RegisterResponse,
  RolePermissionPolicy,
  User,
  UserSession,
} from "../types";

export const authApi = {
  login: async (payload: LoginPayload): Promise<LoginResponse> => {
    const res = await api.post<LoginResponse>("/auth/login/", payload);
    return res.data;
  },

  register: async (payload: RegisterPayload): Promise<RegisterResponse> => {
    const res = await api.post<RegisterResponse>("/auth/register/", payload);
    return res.data;
  },

  logout: async (refresh?: string | null): Promise<{ detail: string }> => {
    const res = await api.post<{ detail: string }>("/auth/logout/", { refresh });
    return res.data;
  },

  refreshToken: async (refresh: string): Promise<{ access: string; refresh?: string }> => {
    const res = await api.post<{ access: string; refresh?: string }>("/auth/refresh/", { refresh });
    return res.data;
  },

  getMe: async (): Promise<User> => {
    const res = await api.get<User>("/auth/me/");
    return res.data;
  },

  updateMe: async (payload: Partial<Pick<User, "first_name" | "last_name" | "phone">>): Promise<User> => {
    const res = await api.patch<User>("/auth/me/", payload);
    return res.data;
  },

  changePassword: async (payload: ChangePasswordPayload): Promise<{ detail: string }> => {
    const res = await api.post<{ detail: string }>("/auth/change-password/", payload);
    return res.data;
  },

  mfaAction: async (payload: MFAActionPayload): Promise<MFASetupResponse> => {
    const res = await api.post<MFASetupResponse>("/auth/mfa/", payload);
    return res.data;
  },

  // Users
  listUsers: async (params?: ListQueryParams): Promise<PaginatedResponse<User>> => {
    const res = await api.get<PaginatedResponse<User>>("/auth/users/", { params });
    return res.data;
  },

  getUser: async (id: string): Promise<User> => {
    const res = await api.get<User>(`/auth/users/${id}/`);
    return res.data;
  },

  createUser: async (payload: AdminCreateUserPayload): Promise<User> => {
    const res = await api.post<User>("/auth/users/", payload);
    return res.data;
  },

  updateUser: async (id: string, payload: Partial<User>): Promise<User> => {
    const res = await api.patch<User>(`/auth/users/${id}/`, payload);
    return res.data;
  },

  deleteUser: async (id: string): Promise<void> => {
    await api.delete(`/auth/users/${id}/`);
  },

  unlockUser: async (id: string): Promise<{ detail: string }> => {
    const res = await api.post<{ detail: string }>(`/auth/users/${id}/unlock/`);
    return res.data;
  },

  // Sessions
  listSessions: async (params?: ListQueryParams): Promise<PaginatedResponse<UserSession>> => {
    const res = await api.get<PaginatedResponse<UserSession>>("/auth/sessions/", { params });
    return res.data;
  },

  // Role Permission Policies
  listPolicies: async (params?: ListQueryParams): Promise<PaginatedResponse<RolePermissionPolicy>> => {
    const res = await api.get<PaginatedResponse<RolePermissionPolicy>>("/auth/policies/", { params });
    return res.data;
  },

  createPolicy: async (payload: Omit<RolePermissionPolicy, "id">): Promise<RolePermissionPolicy> => {
    const res = await api.post<RolePermissionPolicy>("/auth/policies/", payload);
    return res.data;
  },

  updatePolicy: async (
    id: string,
    payload: Partial<Omit<RolePermissionPolicy, "id">>
  ): Promise<RolePermissionPolicy> => {
    const res = await api.patch<RolePermissionPolicy>(`/auth/policies/${id}/`, payload);
    return res.data;
  },

  deletePolicy: async (id: string): Promise<void> => {
    await api.delete(`/auth/policies/${id}/`);
  },
};
