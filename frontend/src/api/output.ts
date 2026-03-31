import apiClient from "./client";
import type {
  FinalOutput,
  FinalOutputDetail,
  GenerateOutputRequest,
  PaginatedResponse,
} from "../types";

export const outputApi = {
  list: (params: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<FinalOutput>>("/output", { params }),
  get: (id: number) =>
    apiClient.get<FinalOutputDetail>(`/output/${id}`),
  generate: (data: GenerateOutputRequest) =>
    apiClient.post<FinalOutputDetail>("/output/generate", data),
  delete: (id: number) =>
    apiClient.delete(`/output/${id}`),
};
