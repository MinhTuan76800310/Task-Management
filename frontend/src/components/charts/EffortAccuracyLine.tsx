import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

interface Point {
  day: string;
  avg_estimate_hours: number;
}

export default function EffortAccuracyLine({ points, actualByDay }: { points: Point[]; actualByDay: Record<string, number> }) {
  const rows = points.map((p) => ({
    day: p.day,
    estimate: p.avg_estimate_hours,
    actual: actualByDay[p.day] || 0,
  }));
  return (
    <ResponsiveContainer width="100%" height={300}>
      <LineChart data={rows}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="day" />
        <YAxis />
        <Tooltip />
        <Legend />
        <Line type="monotone" dataKey="estimate" stroke="#3b82f6" />
        <Line type="monotone" dataKey="actual" stroke="#10b981" />
      </LineChart>
    </ResponsiveContainer>
  );
}