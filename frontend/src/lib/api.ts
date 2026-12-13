import type { components } from '../types/api';

export type HealthResponse = {
  status: string;
  contract_version: string;
  stubs: string[];
};

export type ApiAnalysisResult = components['schemas']['AnalysisResult'];

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000';

export async function getHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE}/api/v1/health`);
  if (!response.ok) throw new Error(`Health request failed (${response.status}).`);
  return (await response.json()) as HealthResponse;
}
