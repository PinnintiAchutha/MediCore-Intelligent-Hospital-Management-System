import { aiApi as aiHttpClient, api } from "./client";
import type {
  AdmissionForecastRequest,
  AdmissionForecastResponse,
  AIHealthResponse,
  AIProxyInvokeResponse,
  AIProxyRequest,
  AIProxyStatusResponse,
  MedicineForecastRequest,
  MedicineForecastResponse,
  ModelRegistryResponse,
  NoShowPredictionRequest,
  NoShowPredictionResponse,
  OCRExtractResponse,
  ResourceOptimizeRequest,
  ResourceOptimizeResponse,
  TrainRequest,
  TrainResponse,
} from "../types";

export const aiServiceApi = {
  // Direct FastAPI microservice endpoints (/api/v1/ai/*)
  getHealth: async (): Promise<AIHealthResponse> => {
    const res = await aiHttpClient.get<AIHealthResponse>("/health");
    return res.data;
  },

  getModels: async (): Promise<ModelRegistryResponse> => {
    const res = await aiHttpClient.get<ModelRegistryResponse>("/models");
    return res.data;
  },

  trainModels: async (payload?: TrainRequest): Promise<TrainResponse> => {
    const res = await aiHttpClient.post<TrainResponse>("/train", payload ?? {});
    return res.data;
  },

  forecastAdmissions: async (
    payload: AdmissionForecastRequest
  ): Promise<AdmissionForecastResponse> => {
    const res = await aiHttpClient.post<AdmissionForecastResponse>("/forecast/admissions", payload);
    return res.data;
  },

  predictNoShow: async (payload: NoShowPredictionRequest): Promise<NoShowPredictionResponse> => {
    const res = await aiHttpClient.post<NoShowPredictionResponse>("/predict/noshow", payload);
    return res.data;
  },

  forecastMedicine: async (
    payload: MedicineForecastRequest
  ): Promise<MedicineForecastResponse> => {
    const res = await aiHttpClient.post<MedicineForecastResponse>("/forecast/medicine", payload);
    return res.data;
  },

  extractOcr: async (file: File, documentHint?: string): Promise<OCRExtractResponse> => {
    const formData = new FormData();
    formData.append("file", file);
    if (documentHint) {
      formData.append("document_hint", documentHint);
    }
    const res = await aiHttpClient.post<OCRExtractResponse>("/ocr/extract", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return res.data;
  },

  optimizeResources: async (
    payload: ResourceOptimizeRequest
  ): Promise<ResourceOptimizeResponse> => {
    const res = await aiHttpClient.post<ResourceOptimizeResponse>("/optimize/resources", payload);
    return res.data;
  },

  // Django backend AI proxy endpoints (/api/v1/analytics/ai-proxy/)
  getProxyStatus: async (): Promise<AIProxyStatusResponse> => {
    const res = await api.get<AIProxyStatusResponse>("/analytics/ai-proxy/");
    return res.data;
  },

  invokeProxy: async <T = Record<string, unknown>>(
    payload: AIProxyRequest
  ): Promise<AIProxyInvokeResponse<T>> => {
    const res = await api.post<AIProxyInvokeResponse<T>>("/analytics/ai-proxy/", payload);
    return res.data;
  },
};
