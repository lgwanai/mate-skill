import type { ApiResult, StudioPayload } from './types';

async function decode<T>(response: Response): Promise<T> {
  const data = await response.json();
  if (!response.ok) {
    const message = Array.isArray(data.errors) ? data.errors.join('\n') : data.error;
    throw new Error(message || `请求失败 (${response.status})`);
  }
  return data as T;
}

export async function loadWorkflow(): Promise<StudioPayload> {
  return decode<StudioPayload>(await fetch('/api/workflow'));
}

export async function loadStatus(): Promise<StudioPayload['status']> {
  const result = await decode<{ ok: boolean; status: StudioPayload['status'] }>(await fetch('/api/status'));
  return result.status;
}

export async function saveWorkflow(document: StudioPayload['document']): Promise<ApiResult> {
  return decode<ApiResult>(
    await fetch('/api/workflow', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ schema_version: '1.0', document }),
    })
  );
}

export async function publishWorkflow(document: StudioPayload['document']): Promise<ApiResult> {
  return decode<ApiResult>(
    await fetch('/api/publish', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ schema_version: '1.0', document }),
    })
  );
}
