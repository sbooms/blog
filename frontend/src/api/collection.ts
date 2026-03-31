import apiClient from "./client";
import type {
  CollectedData,
  CollectedDataDetail,
  CollectURLRequest,
  PaginatedResponse,
  ScenarioRequest,
  SNSCollectionResponse,
  TrendCollectionRequest,
  TrendCollectionResponse,
} from "../types";

export const collectionApi = {
  list: (params: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<CollectedData>>("/collection", { params }),
  get: (id: number) =>
    apiClient.get<CollectedDataDetail>(`/collection/${id}`),
  collectURL: (data: CollectURLRequest) =>
    apiClient.post<CollectedData>("/collection/url", data),
  collectTrends: (data: TrendCollectionRequest) =>
    apiClient.post<TrendCollectionResponse>("/collection/trends", data),
  collectSNS: () =>
    apiClient.post<SNSCollectionResponse>("/collection/sns"),
  generateScenario: (data: ScenarioRequest) =>
    apiClient.post<CollectedData>("/collection/scenario", data),
  summarize: (id: number) =>
    apiClient.post<CollectedDataDetail>(`/collection/${id}/summarize`),
  confirm: (id: number) =>
    apiClient.post<CollectedData>(`/collection/${id}/confirm`),
  delete: (id: number) =>
    apiClient.delete(`/collection/${id}`),
};
