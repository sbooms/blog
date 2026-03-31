import apiClient from "./client";
import type {
  DashboardStats,
  PromptCreateRequest,
  PromptTemplate,
  PromptUpdateRequest,
  ScheduleConfig,
  Setting,
} from "../types";

export const adminApi = {
  // Dashboard
  getDashboard: () =>
    apiClient.get<DashboardStats>("/admin/dashboard"),

  // Settings
  getSettings: () =>
    apiClient.get<Setting[]>("/admin/settings"),
  updateSetting: (key: string, value: string) =>
    apiClient.put<Setting>(`/admin/settings/${key}`, { value }),

  // Schedules
  getSchedules: () =>
    apiClient.get<ScheduleConfig[]>("/admin/schedules"),
  updateSchedule: (id: number, data: { cron_expression?: string; enabled?: boolean }) =>
    apiClient.put<ScheduleConfig>(`/admin/schedules/${id}`, data),
  triggerSchedule: (id: number) =>
    apiClient.post(`/admin/schedules/${id}/trigger`),

  // Prompts
  getPrompts: () =>
    apiClient.get<PromptTemplate[]>("/admin/prompts"),
  createPrompt: (data: PromptCreateRequest) =>
    apiClient.post<PromptTemplate>("/admin/prompts", data),
  updatePrompt: (id: number, data: PromptUpdateRequest) =>
    apiClient.put<PromptTemplate>(`/admin/prompts/${id}`, data),
  deletePrompt: (id: number) =>
    apiClient.delete(`/admin/prompts/${id}`),
};
