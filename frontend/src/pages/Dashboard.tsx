import { useCallback, useEffect, useMemo, useState } from 'react';
import AgentPromptBox from '../components/AgentPromptBox';
import FilterBar, { FilterState } from '../components/FilterBar';
import StatusStackedBar from '../components/charts/StatusStackedBar';
import WIPWatchlist, { RiskFlag } from '../components/charts/WIPWatchlist';
import EffortAccuracyLine from '../components/charts/EffortAccuracyLine';
import ThroughputBar from '../components/charts/ThroughputBar';
import { fetchStatusBreakdown } from '../lib/api';

const API = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export default function Dashboard() {
  const [filter, setFilter] = useState<FilterState>({ projects: [], rangeDays: 30 });
  const [status, setStatus] = useState<Record<string, Record<string, number>>>({});
  const [risks, setRisks] = useState<RiskFlag[]>([]);
  const [effort, setEffort] = useState<{ day: string; avg_estimate_hours: number }[]>([]);
  const [throughput, setThroughput] = useState<{ week: string; done: number; validated: number }[]>([]);
  const [refreshKey, setRefreshKey] = useState(0);

  const refresh = useCallback(() => setRefreshKey((k) => k + 1), []);

  useEffect(() => {
    fetchStatusBreakdown().then(setStatus);
    fetch(`${API}/api/dashboard/wip-watchlist`).then((r) => r.json()).then(setRisks);
    fetch(`${API}/api/dashboard/effort-accuracy?days=${filter.rangeDays}`).then((r) => r.json()).then(setEffort);
    fetch(`${API}/api/dashboard/throughput`).then((r) => r.json()).then(setThroughput);
  }, [filter.rangeDays, refreshKey]);

  const projects = useMemo(() => Object.keys(status), [status]);

  return (
    <main style={{ padding: 16, fontFamily: 'system-ui, sans-serif' }}>
      <h1>Personal Task Dashboard</h1>
      <AgentPromptBox onCreated={refresh} />
      <FilterBar availableProjects={projects} value={filter} onChange={setFilter} />
      <section>
        <h2>Status Breakdown</h2>
        <StatusStackedBar data={status} />
      </section>
      <section>
        <h2>WIP Watchlist</h2>
        <WIPWatchlist flags={risks} />
      </section>
      <section>
        <h2>Effort Accuracy</h2>
        <EffortAccuracyLine points={effort} actualByDay={{}} />
      </section>
      <section>
        <h2>Throughput</h2>
        <ThroughputBar points={throughput} />
      </section>
    </main>
  );
}