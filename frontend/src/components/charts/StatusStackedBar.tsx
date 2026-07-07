import {
  Bar,
  BarChart,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

interface Props {
  data: Record<string, Record<string, number>>;
}

const STATUS_ORDER = ['backlog', 'in_progress', 'done', 'validated'] as const;
const COLORS: Record<string, string> = {
  backlog: '#94a3b8',
  in_progress: '#f59e0b',
  done: '#10b981',
  validated: '#3b82f6',
};

export default function StatusStackedBar({ data }: Props) {
  const rows = Object.entries(data).map(([project, byStatus]) => ({
    project,
    ...STATUS_ORDER.reduce<Record<string, number>>(
      (acc, status) => ({ ...acc, [status]: byStatus[status] || 0 }),
      {}
    ),
  }));

  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={rows}>
        <XAxis dataKey="project" />
        <YAxis allowDecimals={false} />
        <Tooltip />
        <Legend />
        {STATUS_ORDER.map((status) => (
          <Bar key={status} dataKey={status} stackId="a" fill={COLORS[status]} />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}