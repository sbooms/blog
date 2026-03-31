import apiClient from "./client";
import type {
  ManualProcessRequest,
  ManualProcessResponse,
  PaginatedResponse,
  ProcessedData,
  ProcessedDataDetail,
  UpdateDraftRequest,
} from "../types";

export const processingApi = {
  list: (params: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<ProcessedData>>("/processing", { params }),
  get: (id: number) =>
    apiClient.get<ProcessedDataDetail>(`/processing/${id}`),
  processManual: (data: ManualProcessRequest) =>
    apiClient.post<ManualProcessResponse>("/processing/manual", data),
  updateDraft: (id: number, data: UpdateDraftRequest) =>
    apiClient.put<ProcessedDataDetail>(`/processing/${id}`, data),
  delete: (id: number) =>
    apiClient.delete(`/processing/${id}`),
};
