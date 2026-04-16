import { useRef, useState } from 'react'
import { UploadCloud } from 'lucide-react'

export default function UploadZone({ accept, multiple, onFiles, types }) {
  const [dragging, setDragging] = useState(false)
  const ref = useRef()

  const handle = (files) => { if (files.length) onFiles(Array.from(files)) }

  return (
    <div
      className={`upload-zone${dragging ? ' dragging' : ''}`}
      onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => { e.preventDefault(); setDragging(false); handle(e.dataTransfer.files) }}
      onClick={() => ref.current.click()}
    >
      <input ref={ref} type="file" accept={accept} multiple={multiple} style={{ display: 'none' }}
        onChange={(e) => handle(e.target.files)} />
      <div className="upload-zone-icon"><UploadCloud size={28} strokeWidth={1.4} /></div>
      <div className="upload-zone-title">Glisser ou cliquer pour importer</div>
      <div className="upload-zone-sub">Max 50 MB par fichier</div>
      <div className="type-pills">
        {types.map(t => <span key={t} className="type-pill">{t}</span>)}
      </div>
    </div>
  )
}
