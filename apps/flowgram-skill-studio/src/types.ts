import type { WorkflowJSON } from '@flowgram.ai/free-layout-editor';

export type PublishState = 'draft' | 'published' | 'building' | 'waiting_user' | 'packaged' | 'failed';

export interface StudioStatus {
  state: PublishState;
  revision: number;
  updated_at?: string;
  publish_id?: string;
  zip_path?: string;
  error?: string;
}

export interface StudioPayload {
  schema_version: '1.0';
  document: WorkflowJSON;
  status: StudioStatus;
}

export interface ApiResult {
  ok: boolean;
  status: StudioStatus;
  errors?: string[];
  files?: string[];
}

export interface NodeData {
  title: string;
  slug: string;
  category: 'start' | 'stage' | 'condition' | 'tool' | 'gate';
  description: string;
  enabled: boolean;
  inputs: string;
  process: string;
  outputs: string;
  gate: string;
  exception: string;
  successCriteria: string;
  failureCriteria: string;
  timeoutSeconds: number;
  maxRetries: number;
  requiredArtifacts: string;
  externalSkills: string;
  instructionTarget: string;
  allowedActions: string;
  prohibitedActions: string;
  completionReceipt: string;
  testScenario: string;
  testInput: string;
  testExecution: string;
  testExpected: string;
  testCleanup: string;
  inputSource?: 'previous' | 'user' | 'file' | 'system' | 'none';
  actionType?: 'summarize' | 'extract' | 'create' | 'transform' | 'notify' | 'save' | 'custom';
  outputType?: 'text' | 'structured' | 'file' | 'decision' | 'message';
  reviewMode?: 'auto' | 'confirm' | 'completeness' | 'custom';
  errorStrategy?: 'retry_then_ask' | 'ask' | 'skip' | 'stop';
  toolType?: 'browser' | 'file' | 'message' | 'sheet' | 'existing-skill' | 'other';
  branches?: ConditionBranch[];
  skillId?: string;
  skillName?: string;
  commandPrefix?: string;
  version?: string;
  globalRules?: string;
}

export interface ConditionBranch {
  id: string;
  label: string;
  expression: string;
  operator?: 'contains' | 'equals' | 'greater' | 'less' | 'empty' | 'not_empty' | 'ai' | 'custom';
  value?: string;
  isElse?: boolean;
}
