import { FileText, X } from 'lucide-react'

const fmt = (b) => b > 1048576 ? (b / 1048576).toFixed(1) + ' MB' : (b / 1024).toFixed(0) + ' KB'

export default function FileList({ files, onRemove }) {
  if (!files.length) return null
  return (
    <div className="file-list">
      {files.map((f) => (
        <div key={f.name} className="file-row">
          <FileText size={14} className="file-row-icon" strokeWidth={1.6} />
          <span className="file-row-name">{f.name}</span>
          <span className="file-row-size">{fmt(f.size)}</span>
          <button className="file-row-remove" onClick={() => onRemove(f.name)}>
            <X size={13} strokeWidth={2} />
          </button>
        </div>
      ))}
    </div>
  )
}
