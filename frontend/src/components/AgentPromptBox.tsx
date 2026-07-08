import { useState } from 'react';

interface AgentResponse {
  task: { id: string; title: string; status: string; project: string; priority: string; estimate_hours?: number };
  estimate_reasoning: string;
  risk_flags: { kind: string; severity: string; message: string }[];
}

const API = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export default function AgentPromptBox({ onCreated }: { onCreated?: () => void }) {
  const [prompt, setPrompt] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<AgentResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const submit = async () => {
    if (!prompt.trim()) return;
    setSubmitting(true);
    setError(null);
    setResult(null);
    try {
      const res = await fetch(`${API}/api/agent`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: prompt.trim() }),
      });
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}: ${await res.text()}`);
      }
      const data: AgentResponse = await res.json();
      setResult(data);
      setPrompt('');
      onCreated?.();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section style={{ border: '1px solid #e2e8f0', borderRadius: 8, padding: 16, marginBottom: 16 }}>
      <h2 style={{ marginTop: 0 }}>Create task with the agent</h2>
      <textarea
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
        placeholder="e.g. Implement OTA rollback module, high priority, ~8 hours"
        rows={3}
        style={{ width: '100%', fontFamily: 'inherit', fontSize: 14, padding: 8, boxSizing: 'border-box' }}
        disabled={submitting}
      />
      <div style={{ marginTop: 8 }}>
        <button onClick={submit} disabled={submitting || !prompt.trim()}>
          {submitting ? 'Creating…' : 'Create task'}
        </button>
      </div>
      {error && (
        <p style={{ color: '#b91c1c', marginTop: 8 }}>Error: {error}</p>
      )}
      {result && (
        <div style={{ marginTop: 12, padding: 12, background: '#f0fdf4', borderRadius: 6 }}>
          <p style={{ margin: 0, fontWeight: 600 }}>{result.task.title}</p>
          <p style={{ margin: '4px 0', fontSize: 13, color: '#475569' }}>
            {result.task.id} · {result.task.project} · {result.task.priority}
            {result.task.estimate_hours != null && ` · ${result.task.estimate_hours}h estimate`}
          </p>
          {result.estimate_reasoning && (
            <p style={{ margin: '4px 0', fontSize: 13, fontStyle: 'italic' }}>
              {result.estimate_reasoning}
            </p>
          )}
          {result.risk_flags.length > 0 && (
            <ul style={{ margin: '4px 0', paddingLeft: 20, fontSize: 13, color: '#b91c1c' }}>
              {result.risk_flags.map((rf, i) => (
                <li key={i}><strong>{rf.kind}</strong> ({rf.severity}): {rf.message}</li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}