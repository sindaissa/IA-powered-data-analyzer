export default function MetricsRow({ metrics }) {
  return (
    <div className="metrics">
      {metrics.map(({ val, label }) => (
        <div key={label} className="metric">
          <div className="metric-val">{val}</div>
          <div className="metric-lbl">{label}</div>
        </div>
      ))}
    </div>
  )
}
