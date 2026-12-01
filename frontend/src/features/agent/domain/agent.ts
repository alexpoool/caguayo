export type JobState = 'pending' | 'running' | 'completed' | 'failed';

export interface Conversation {
  id: string;
  title: string;
  created_at?: string;
}

export interface Citation {
  label: string;
  evidence: {
    reference: string;
    table?: string;
    record_id?: number;
    tool?: string;
    source_tables?: string[];
    filters?: Record<string, unknown>;
    observed_at?: string;
    facts: Record<string, unknown>;
  };
}

export interface GroundedAnswer {
  status: 'answered' | 'abstained';
  answer: string;
  reason: string | null;
  citations: Citation[];
  partial_evidence: boolean;
  metrics: { total_ms: number };
}

export interface AgentJob {
  id: string;
  question: string;
  state: JobState;
  created_at: string;
  finished_at: string | null;
  error_code: string | null;
  restricted: boolean;
  result: GroundedAnswer | null;
}

export interface AgentApi {
  status(signal: AbortSignal): Promise<{ enabled: boolean }>;
  conversations(signal: AbortSignal): Promise<Conversation[]>;
  create(title: string, signal: AbortSignal): Promise<Conversation>;
  history(id: string, signal: AbortSignal): Promise<AgentJob[]>;
  enqueue(id: string, jobId: string, question: string, signal: AbortSignal): Promise<{ id: string; state: JobState }>;
}
