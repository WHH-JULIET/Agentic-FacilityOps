import type { LucideIcon } from "lucide-react";

export default function MetricCard({
  label,
  value,
  detail,
  icon: Icon,
  tone = "navy",
}: {
  label: string;
  value: string;
  detail?: string;
  icon: LucideIcon;
  tone?: "navy" | "orange" | "blue" | "green";
}) {
  return (
    <article className="metric-card">
      <div className={`metric-icon metric-${tone}`}>
        <Icon size={18} />
      </div>
      <p className="metric-label">{label}</p>
      <p className="metric-value">{value}</p>
      {detail && <p className="metric-detail">{detail}</p>}
    </article>
  );
}
