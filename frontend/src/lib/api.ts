const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export async function fetchTasks(): Promise<unknown[]> {
  const response = await fetch(`${BASE_URL}/api/tasks`);
  return response.json();
}

export async function postAgentPrompt(prompt: string): Promise<unknown> {
  const response = await fetch(`${BASE_URL}/api/agent`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt }),
  });
  return response.json();
}

export async function fetchStatusBreakdown(): Promise<Record<string, Record<string, number>>> {
  const response = await fetch(`${BASE_URL}/api/dashboard/status-breakdown`);
  return response.json();
}