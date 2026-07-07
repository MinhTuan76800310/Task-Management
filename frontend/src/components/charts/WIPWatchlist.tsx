export export interface RiskFlag {
  task_id?: string | null;
  kind: 'stale' | 'overdue' | 'wip_exceeded' | 'estimate_outlier';
  severity: 'low' | 'medium' | 'high';
  message: string;
}

export default function WIPWatchlist({ flags }: { flags: RiskFlag[] }) {
  return (
    <table className="wip-watchlist">
      <thead>
        <tr>
          <th>Severity</th>
          <th>Type</th>
          <th>Message</th>
        </tr>
      </thead>
      <tbody>
        {flags.map((flag, i) => (
          <tr key={i}>
            <td>{flag.severity}</td>
            <td>{flag.kind}</td>
            <td>{flag.message}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}