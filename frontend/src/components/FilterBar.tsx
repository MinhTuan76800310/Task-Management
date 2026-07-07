export interface FilterState {
  projects: string[];
  rangeDays: number;
}

interface Props {
  availableProjects: string[];
  value: FilterState;
  onChange: (next: FilterState) => void;
}

export default function FilterBar({ availableProjects, value, onChange }: Props) {
  const toggle = (project: string) => {
    const next = value.projects.includes(project)
      ? value.projects.filter((p) => p !== project)
      : [...value.projects, project];
    onChange({ ...value, projects: next });
  };

  return (
    <div className="filter-bar">
      <div>
        {availableProjects.map((p) => (
          <label key={p} style={{ marginRight: 8 }}>
            <input
              type="checkbox"
              checked={value.projects.includes(p)}
              onChange={() => toggle(p)}
            />
            {p}
          </label>
        ))}
      </div>
      <select
        value={value.rangeDays}
        onChange={(e) => onChange({ ...value, rangeDays: Number(e.target.value) })}
      >
        <option value={7}>7d</option>
        <option value={30}>30d</option>
        <option value={90}>90d</option>
        <option value={-1}>All</option>
      </select>
    </div>
  );
}