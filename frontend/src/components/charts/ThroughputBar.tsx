import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

interface Point {
  week: string;
  done: number;
  validated: number;
}

export default function ThroughputBar({ points }: { points: Point[] }) {
  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={points}>
        <XAxis dataKey="week" />
        <YAxis allowDecimals={false} />
        <Tooltip />
        <Bar dataKey="done" stackId="a" fill="#10b981" />
        <Bar dataKey="validated" stackId="a" fill="#3b82f6" />
      </BarChart>
    </ResponsiveContainer>
  );
}