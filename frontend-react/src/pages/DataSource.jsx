import { useState } from 'react'

// user_id unique par session navigateur
const USER_ID = sessionStorage.getItem('user_id') || (() => {
  const id = crypto.randomUUID()
  sessionStorage.setItem('user_id', id)
  return id
})()
import { Database, Upload, BookOpen, Server, Layers, Eye, EyeOff } from 'lucide-react'
import Alert from '../components/ui/Alert'
import UploadZone from '../components/ui/UploadZone'
import FileList from '../components/ui/FileList'
import MetricsRow from '../components/ui/MetricsRow'

const API = '/api'

/* ── DB ── */
const DB_TYPES = [
  { id: 'postgresql', label: 'PostgreSQL', port: '5433', note: 'Recommandé' },
  { id: 'mysql',      label: 'MySQL',      port: '3307', note: 'Compatible'  },
  { id: 'sqlite',     label: 'SQLite',     port: '0',    note: 'Local'       },
  { id: 'mssql',      label: 'SQL Server', port: '1434', note: 'Enterprise'  },
]

function DbIcon({ id }) {
  const style = { width: 20, height: 20, strokeWidth: 1.6 }
  if (id === 'postgresql' || id === 'mysql' || id === 'mssql') return <Server {...style} size={18} />
  return <Layers {...style} size={18} />
}

function TabDB({ onPipelineDone }) {
  const [dbType, setDbType] = useState('postgresql')
  const [form, setForm] = useState({ host: 'localhost', port: '5433', database: '', user: '', password: '' })
  const [showPwd, setShowPwd] = useState(false)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const set = (k) => (e) => setForm(f => ({ ...f, [k]: e.target.value }))

  const connect = async () => {
    if (!form.database) { setError('Nom de la base requis'); return }
    setLoading(true); setError(null); setResult(null)
    try {
      const r = await fetch(`${API}/connect-db`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ db_type: dbType, ...form, port: parseInt(form.port), user_id: USER_ID }),
      })
      if (!r.ok) {
        let detail = `Erreur serveur (${r.status})`
        try {
          const d = await r.json()
          if (d.detail) detail = typeof d.detail === 'string' ? d.detail : JSON.stringify(d.detail)
        } catch {}
        throw new Error(detail)
      }
      const data = await r.json()
      setResult(data); onPipelineDone(data)
    } catch (e) { setError(e.message) }
    finally { setLoading(false) }
  }

  return (
    <div>
      <div className="section-title">Type</div>
      <div className="db-grid">
        {DB_TYPES.map(d => (
          <button
            key={d.id}
            className={`db-card${dbType === d.id ? ' selected' : ''}`}
            onClick={() => { setDbType(d.id); setForm(f => ({ ...f, port: d.port })) }}
          >
            <div className="db-card-icon">
              <DbIcon id={d.id} />
            </div>
            <div className="db-card-name">{d.label}</div>
            <div className="db-card-desc">{d.note}</div>
          </button>
        ))}
      </div>

      <div className="section-title">Connexion</div>
      <div className="card">
        {dbType !== 'sqlite' ? (
          <div className="form-grid">
            <div className="field">
              <label>Hôte</label>
              <input className="input" value={form.host} onChange={set('host')} placeholder="localhost" autoComplete="off" />
            </div>
            <div className="field">
              <label>Port</label>
              <input className="input" value={form.port} onChange={set('port')} placeholder="5432" autoComplete="off" />
            </div>
            <div className="field">
              <label>Base de données</label>
              <input className="input" value={form.database} onChange={set('database')} placeholder="ma_base" autoComplete="off" />
            </div>
            <div className="field">
              <label>Utilisateur</label>
              <input className="input" value={form.user} onChange={set('user')} placeholder="admin" autoComplete="username" name="db-username" />
            </div>
            <div className="field span-2">
              <label>Mot de passe</label>
              <div className="input-wrap">
                <input
                  className="input"
                  type={showPwd ? 'text' : 'password'}
                  value={form.password}
                  onChange={set('password')}
                  placeholder="••••••••"
                  autoComplete="current-password"
                  name="db-password"
                />
                <button type="button" className="input-eye" onClick={() => setShowPwd(v => !v)} tabIndex={-1}>
                  {showPwd ? <EyeOff size={15} strokeWidth={2} /> : <Eye size={15} strokeWidth={2} />}
                </button>
              </div>
            </div>
          </div>
        ) : (
          <div className="field">
            <label>Chemin du fichier</label>
            <input className="input" value={form.database} onChange={set('database')} placeholder="/chemin/vers/base.db" />
          </div>
        )}

        {error && <Alert type="error">{error}</Alert>}

        {result && (
          <>
            <Alert type="success">Pipeline terminé — schéma indexé dans Neo4j et Qdrant.</Alert>
            <MetricsRow metrics={[
              { val: result?.neo4j?.tables    || 0, label: 'Tables' },
              { val: result?.neo4j?.columns   || 0, label: 'Colonnes' },
              { val: result?.neo4j?.relations || 0, label: 'Relations' },
              { val: result?.qdrant?.schema_count || 0, label: 'Embeddings' },
            ]} />
            {result?.tables && (
              <div className="tables-grid">
                {result.tables.map(t => <span key={t} className="table-tag">{t}</span>)}
              </div>
            )}
          </>
        )}

        <button className="btn btn-primary btn-full btn-lg" style={{ marginTop: 16 }} onClick={connect} disabled={loading}>
          {loading ? <><span className="spinner" /> Connexion en cours...</> : 'Connecter et lancer le pipeline'}
        </button>
      </div>
    </div>
  )
}

/* ── FILES ── */
function TabFiles({ onPipelineDone }) {
  const [files, setFiles] = useState([])
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const addFiles = (inc) => setFiles(prev => {
    const names = new Set(prev.map(f => f.name))
    return [...prev, ...inc.filter(f => !names.has(f.name) && f.size <= 52428800)]
  })

  const upload = async () => {
    setLoading(true); setError(null); setResult(null)
    try {
      const fd = new FormData()
      files.forEach(f => fd.append('files', f, f.name))
      const r = await fetch(`${API}/upload-files`, { method: 'POST', body: fd })
      if (!r.ok) { const d = await r.json(); throw new Error(d.detail || 'Erreur') }
      const data = await r.json(); setResult(data); onPipelineDone(data)
    } catch (e) { setError(e.message) }
    finally { setLoading(false) }
  }

  return (
    <div>
      <UploadZone accept=".csv,.xlsx,.xls,.json" multiple onFiles={addFiles} types={['CSV', 'XLSX', 'JSON']} />
      <FileList files={files} onRemove={n => setFiles(f => f.filter(x => x.name !== n))} />
      {error && <Alert type="error">{error}</Alert>}
      {result && (
        <>
          <Alert type="success">Ingestion et pipeline terminés.</Alert>
          <MetricsRow metrics={[
            { val: result?.neo4j?.tables    || 0, label: 'Tables' },
            { val: result?.neo4j?.columns   || 0, label: 'Colonnes' },
            { val: result?.neo4j?.relations || 0, label: 'Relations' },
            { val: result?.qdrant?.schema_count || 0, label: 'Embeddings' },
          ]} />
        </>
      )}
      <button className="btn btn-primary btn-full btn-lg" onClick={upload}
        disabled={!files.length || loading} style={{ marginTop: 4 }}>
        {loading ? <><span className="spinner" /> Pipeline en cours...</> : `Lancer le pipeline (${files.length} fichier${files.length > 1 ? 's' : ''})`}
      </button>
    </div>
  )
}

/* ── DOCS ── */
function TabDocs() {
  const [docs, setDocs] = useState([])
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const addDocs = (inc) => setDocs(prev => {
    const names = new Set(prev.map(f => f.name))
    return [...prev, ...inc.filter(f => !names.has(f.name))]
  })

  const vectorize = async () => {
    setLoading(true); setError(null); setResult(null)
    try {
      const fd = new FormData()
      docs.forEach(f => fd.append('docs', f, f.name))
      const r = await fetch(`${API}/upload-docs`, { method: 'POST', body: fd })
      if (!r.ok) { const d = await r.json(); throw new Error(d.detail || 'Erreur') }
      setResult(await r.json())
    } catch (e) { setError(e.message) }
    finally { setLoading(false) }
  }

  return (
    <div>
      <UploadZone accept=".pdf,.txt,.md" multiple onFiles={addDocs} types={['PDF', 'TXT', 'MD']} />
      <FileList files={docs} onRemove={n => setDocs(d => d.filter(x => x.name !== n))} />
      {error && <Alert type="error">{error}</Alert>}
      {result && (
        <Alert type="success">
          {result.files_processed} document(s) — {result.chunks_vectorized} chunks vectorisés
        </Alert>
      )}
      <button className="btn btn-primary btn-full btn-lg" onClick={vectorize}
        disabled={!docs.length || loading} style={{ marginTop: 4 }}>
        {loading ? <><span className="spinner" /> Vectorisation...</> : `Vectoriser (${docs.length} fichier${docs.length > 1 ? 's' : ''})`}
      </button>
    </div>
  )
}

/* ── PAGE ── */
const TABS = [
  { label: 'Base de données', Icon: Database },
  { label: 'Fichiers',        Icon: Upload   },
  { label: 'Documentation',   Icon: BookOpen },
]

export default function DataSource({ onPipelineDone }) {
  const [tab, setTab] = useState(0)

  return (
    <div>
      <div className="tab-bar">
        {TABS.map(({ label, Icon }, i) => (
          <button key={i} className={`tab-btn${tab === i ? ' active' : ''}`} onClick={() => setTab(i)}>
            <Icon size={14} strokeWidth={2} /> {label}
          </button>
        ))}
      </div>

      {tab === 0 && <TabDB onPipelineDone={onPipelineDone} />}
      {tab === 1 && <TabFiles onPipelineDone={onPipelineDone} />}
      {tab === 2 && <TabDocs />}
    </div>
  )
}
