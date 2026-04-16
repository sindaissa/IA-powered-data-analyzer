import { useState, useRef, useEffect } from 'react'
import { ArrowUp, Database, ChevronDown, ChevronUp, Tag, Zap } from 'lucide-react'

const API = '/api'

const USER_ID = sessionStorage.getItem('user_id') || (() => {
  const id = crypto.randomUUID()
  sessionStorage.setItem('user_id', id)
  return id
})()

// ── SQL Block ────────────────────────────────────────────────────────────────
function SqlBlock({ sql }) {
  const [open, setOpen] = useState(false)
  const [copied, setCopied] = useState(false)
  const copy = () => { navigator.clipboard.writeText(sql); setCopied(true); setTimeout(() => setCopied(false), 1500) }
  return (
    <div className="sql-block" style={{ marginBottom: 8 }}>
      <div className="sql-head" style={{ cursor: 'pointer', userSelect: 'none' }} onClick={() => setOpen(o => !o)}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <Zap size={11} strokeWidth={2.5} style={{ color: 'var(--blue)' }} />
          <span className="sql-label">SQL GÉNÉRÉ</span>
        </div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          {open && <button className="sql-copy" onClick={e => { e.stopPropagation(); copy() }}>{copied ? '✓ Copié' : 'Copier'}</button>}
          {open ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
        </div>
      </div>
      {open && <pre className="sql-code">{sql}</pre>}
    </div>
  )
}

// ── Sources / Entités ────────────────────────────────────────────────────────
function SourcesBlock({ sources }) {
  if (!sources?.length) return null
  const tables = [...new Set(sources.map(s => s.table).filter(Boolean))]
  if (!tables.length) return null
  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, marginTop: 6 }}>
      {tables.map(t => (
        <span key={t} style={{
          display: 'inline-flex', alignItems: 'center', gap: 3,
          fontSize: 10, fontWeight: 600, padding: '2px 7px',
          borderRadius: 20, border: '1px solid var(--border)',
          background: 'var(--bg-2)', color: 'var(--text-2)',
          letterSpacing: '.04em'
        }}>
          <Tag size={9} strokeWidth={2.5} />
          {t}
        </span>
      ))}
    </div>
  )
}

// ── Rendu markdown simple (tableaux + gras) ──────────────────────────────────
function MarkdownAnswer({ text }) {
  if (!text) return null
  const lines = text.split('\n')
  const elements = []
  let tableRows = []
  let inTable = false

  const flushTable = () => {
    if (!tableRows.length) return
    const [header, , ...body] = tableRows
    const cols = header.split('|').map(c => c.trim()).filter(Boolean)
    elements.push(
      <div key={`tbl-${elements.length}`} style={{ overflowX: 'auto', margin: '8px 0' }}>
        <table style={{ borderCollapse: 'collapse', fontSize: 12, width: '100%' }}>
          <thead>
            <tr>{cols.map((c, i) => (
              <th key={i} style={{ padding: '5px 10px', background: 'var(--bg-2)', border: '1px solid var(--border)', fontWeight: 700, textAlign: 'left' }}>{c}</th>
            ))}</tr>
          </thead>
          <tbody>
            {body.map((row, ri) => {
              const cells = row.split('|').map(c => c.trim()).filter(Boolean)
              return (
                <tr key={ri} style={{ background: ri % 2 === 0 ? 'transparent' : 'var(--bg-2)' }}>
                  {cells.map((c, ci) => (
                    <td key={ci} style={{ padding: '4px 10px', border: '1px solid var(--border)', fontSize: 12 }}>{c}</td>
                  ))}
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    )
    tableRows = []
    inTable = false
  }

  lines.forEach((line, i) => {
    if (line.includes('|')) {
      inTable = true
      tableRows.push(line)
    } else {
      if (inTable) flushTable()
      if (!line.trim()) {
        elements.push(<br key={i} />)
      } else {
        // gras **...**
        const parts = line.split(/(\*\*[^*]+\*\*)/)
        elements.push(
          <div key={i} style={{ lineHeight: 1.6 }}>
            {parts.map((p, j) =>
              p.startsWith('**') && p.endsWith('**')
                ? <strong key={j}>{p.slice(2, -2)}</strong>
                : p
            )}
          </div>
        )
      }
    }
  })
  if (inTable) flushTable()
  return <div>{elements}</div>
}

// ── Suggestions de questions ─────────────────────────────────────────────────
const SUGGESTIONS = [
  'Quel est le CA du mois de janvier 2024 ?',
  'Quel est le panier moyen par categorie ?',
  'Quels SKU ont un stock bas ?',
  'Quel est le taux OTD par transporteur ?',
  'Combien de tickets SAV sont ouverts ?',
  'Quelle est la marge brute par categorie ?',
  'Quel est le turnover de la boutique ?',
  'Montre l\'evolution mensuelle des commandes en 2024',
]

// ── Avatars ──────────────────────────────────────────────────────────────────
function AiAvatar() {
  return <div className="msg-avatar msg-avatar-ai"><Database size={12} strokeWidth={2} /></div>
}
function UserAvatar() {
  return <div className="msg-avatar msg-avatar-user">U</div>
}

// ── Composant principal ──────────────────────────────────────────────────────
export default function Chat({ pipelineReady }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const bottomRef = useRef()

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages, loading])

  const send = async (text) => {
    const q = (text ?? input).trim()
    if (!q || loading) return
    setInput(''); setError(null)
    setMessages(m => [...m, { role: 'user', content: q }])
    setLoading(true)
    try {
      const r = await fetch(`${API}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q, user_id: USER_ID }),
      })
      if (!r.ok) {
        const d = await r.json()
        throw new Error(typeof d.detail === 'string' ? d.detail : JSON.stringify(d.detail))
      }
      const data = await r.json()
      setMessages(m => [...m, {
        role: 'ai',
        content: data.answer || '',
        sql: data.sql_query || null,
        sources: data.sources || [],
      }])
    } catch (e) {
      setError(e.message)
      setMessages(m => m.slice(0, -1))
    } finally { setLoading(false) }
  }

  const onKey = (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() } }

  // ── Empty state ─────────────────────────────────────────────────────────
  if (!pipelineReady) {
    return (
      <div className="empty-state">
        <div className="empty-icon"><Database size={22} strokeWidth={1.4} /></div>
        <div className="empty-title">Aucune source connectée</div>
        <div className="empty-sub">Connectez une source de données pour activer le chat.</div>
      </div>
    )
  }

  const isEmpty = messages.length === 0

  return (
    <div className="chat-wrap" style={{ height: 'calc(100vh - 48px - 56px)', display: 'flex', flexDirection: 'column' }}>

      {/* ── Messages ── */}
      <div className="chat-messages" style={{ flex: 1, overflowY: 'auto', padding: '16px 0' }}>

        {/* Welcome + suggestions */}
        {isEmpty && (
          <div style={{ padding: '24px 16px' }}>
            <div style={{ fontWeight: 700, fontSize: 15, marginBottom: 6, color: 'var(--text)' }}>
              Que voulez-vous savoir sur vos données ?
            </div>
            <div style={{ fontSize: 12, color: 'var(--text-2)', marginBottom: 16 }}>
              Posez une question en langage naturel. L'IA génère automatiquement le SQL.
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 7 }}>
              {SUGGESTIONS.map((s, i) => (
                <button key={i} onClick={() => send(s)} style={{
                  fontSize: 11.5, padding: '6px 12px', borderRadius: 20,
                  border: '1px solid var(--border)', background: 'var(--bg-2)',
                  color: 'var(--text-2)', cursor: 'pointer', transition: 'all .15s',
                  textAlign: 'left',
                }}
                  onMouseEnter={e => { e.target.style.background = 'var(--blue)'; e.target.style.color = '#fff'; e.target.style.borderColor = 'var(--blue)' }}
                  onMouseLeave={e => { e.target.style.background = 'var(--bg-2)'; e.target.style.color = 'var(--text-2)'; e.target.style.borderColor = 'var(--border)' }}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Messages */}
        {messages.map((m, i) => (
          <div key={i} className={`msg-row${m.role === 'user' ? ' user' : ''}`}>
            {m.role === 'ai' && <AiAvatar />}
            <div className={`msg-bubble msg-bubble-${m.role === 'user' ? 'user' : 'ai'}`}>
              {m.role === 'ai' ? (
                <>
                  {m.sql && <SqlBlock sql={m.sql} />}
                  <MarkdownAnswer text={m.content} />
                  <SourcesBlock sources={m.sources} />
                </>
              ) : (
                <div style={{ whiteSpace: 'pre-wrap' }}>{m.content}</div>
              )}
            </div>
            {m.role === 'user' && <UserAvatar />}
          </div>
        ))}

        {/* Loading */}
        {loading && (
          <div className="thinking-row">
            <AiAvatar />
            <div className="thinking-bubble">
              <span className="dot" /><span className="dot" /><span className="dot" />
              <span style={{ fontSize: 10, color: 'var(--text-2)', marginLeft: 6 }}>Analyse en cours...</span>
            </div>
          </div>
        )}

        {/* Error */}
        {error && (
          <div style={{ padding: '8px 16px' }}>
            <div className="notice notice-error">{error}</div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* ── Input bar ── */}
      <div className="chat-input-bar">
        <textarea
          className="chat-textarea"
          placeholder="Posez une question sur vos données..."
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={onKey}
          rows={2}
          disabled={loading}
        />
        <button className="chat-send" onClick={() => send()} disabled={!input.trim() || loading}>
          {loading ? <span className="spinner" /> : <ArrowUp size={16} strokeWidth={2.5} />}
        </button>
      </div>
    </div>
  )
}
