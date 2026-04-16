import { useEffect, useRef, useState, useCallback, useLayoutEffect } from 'react'
import ForceGraph2D from 'react-force-graph-2d'
import { X, RefreshCw, Eye, EyeOff, RotateCcw } from 'lucide-react'

const API = '/api'

const DEFAULT_COLORS = ['#2563eb', '#8a9b1a', '#d4006a', '#0891b2', '#7c3aed', '#d97706', '#059669']

function ColorPicker({ value, onChange }) {
  return (
    <div style={{ display: 'flex', gap: 5, flexWrap: 'wrap', alignItems: 'center' }}>
      {DEFAULT_COLORS.map(c => (
        <button
          key={c}
          onClick={() => onChange(c)}
          style={{
            width: 20, height: 20,
            borderRadius: '50%',
            background: c,
            border: value === c ? '2px solid #0f172a' : '2px solid transparent',
            cursor: 'pointer',
            outline: 'none',
            padding: 0,
          }}
        />
      ))}
      {/* Color picker natif pour couleur personnalisée */}
      <label style={{ position: 'relative', cursor: 'pointer', title: 'Couleur personnalisée' }}>
        <div style={{
          width: 20, height: 20, borderRadius: '50%',
          background: DEFAULT_COLORS.includes(value) ? 'conic-gradient(red,yellow,lime,cyan,blue,magenta,red)' : value,
          border: !DEFAULT_COLORS.includes(value) ? '2px solid #0f172a' : '2px solid transparent',
          overflow: 'hidden',
        }} />
        <input
          type="color"
          value={value}
          onChange={e => onChange(e.target.value)}
          style={{ position: 'absolute', opacity: 0, width: 0, height: 0, pointerEvents: 'none' }}
        />
      </label>
    </div>
  )
}

export default function GraphModal({ onClose }) {
  const [graph, setGraph]           = useState(null)
  const [loading, setLoading]       = useState(true)
  const [error, setError]           = useState(null)
  const [selected, setSelected]     = useState(null)
  const [canvasSize, setCanvasSize] = useState({ w: 0, h: 0 })
  const canvasRef = useRef()
  const [prefs, setPrefs]           = useState(() => {
    try { return JSON.parse(localStorage.getItem('graph_prefs') || '{}') } catch { return {} }
  })
  const fgRef = useRef()

  // Mesure le conteneur canvas pour passer des dimensions explicites à ForceGraph2D
  // (sans ça, le graphe s'expand en pleine largeur et cache le panneau latéral)
  useLayoutEffect(() => {
    if (!canvasRef.current) return
    const obs = new ResizeObserver(([entry]) => {
      const { width, height } = entry.contentRect
      setCanvasSize({ w: Math.floor(width), h: Math.floor(height) })
    })
    obs.observe(canvasRef.current)
    return () => obs.disconnect()
  }, [])

  const savePrefs = (next) => {
    setPrefs(next)
    localStorage.setItem('graph_prefs', JSON.stringify(next))
  }

  const setPref = (nodeId, key, val) => {
    const next = { ...prefs, [nodeId]: { ...(prefs[nodeId] || {}), [key]: val } }
    savePrefs(next)
  }

  const resetPrefs = () => { savePrefs({}); setSelected(null) }

  useEffect(() => {
    fetch(`${API}/graph`)
      .then(r => { if (!r.ok) throw new Error('Erreur chargement graphe'); return r.json() })
      .then(data => { setGraph(data); setLoading(false) })
      .catch(e => { setError(e.message); setLoading(false) })
  }, [])

  const getNodePref = useCallback((id, key, fallback) =>
    prefs[id]?.[key] !== undefined ? prefs[id][key] : fallback
  , [prefs])

  // Build graph data — filter hidden nodes
  const graphData = graph ? {
    nodes: graph.nodes
      .filter(n => !getNodePref(n.id, 'hidden', false))
      .map(n => ({
        ...n,
        label: getNodePref(n.id, 'alias', n.label),
        color: getNodePref(n.id, 'color', DEFAULT_COLORS[0]),
        radius: getNodePref(n.id, 'radius', 10),
        fx: getNodePref(n.id, 'fx', undefined),
        fy: getNodePref(n.id, 'fy', undefined),
      })),
    links: (graph.edges || [])
      .filter(e =>
        !getNodePref(e.source, 'hidden', false) &&
        !getNodePref(e.target, 'hidden', false)
      )
      .map(e => ({ ...e })),
  } : { nodes: [], links: [] }

  const selectedNode = graph?.nodes.find(n => n.id === selected)

  const handleNodeDragEnd = (node) => {
    setPref(node.id, 'fx', node.x)
    setPref(node.id, 'fy', node.y)
  }

  return (
    <div style={{
      position: 'fixed', inset: 0, zIndex: 1000,
      background: 'rgba(15,23,42,.55)', backdropFilter: 'blur(4px)',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
    }}>
      <div style={{
        background: '#fff', borderRadius: 16,
        width: 'calc(100vw - 48px)', height: 'calc(100vh - 48px)',
        display: 'flex', flexDirection: 'column',
        overflow: 'hidden', boxShadow: '0 24px 64px rgba(15,23,42,.18)',
      }}>
        {/* Header */}
        <div style={{
          display: 'flex', alignItems: 'center', gap: 12,
          padding: '14px 20px', borderBottom: '1px solid #e2e8f0', flexShrink: 0,
        }}>
          <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#2563eb' }} />
          <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#8a9b1a' }} />
          <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#d4006a' }} />
          <span style={{ fontWeight: 700, fontSize: 14, marginLeft: 4 }}>Knowledge Graph</span>
          {graph && (
            <span style={{ fontSize: 12, color: '#64748b', marginLeft: 4 }}>
              {graph.nodes.length} tables · {graph.edges.length} relations
            </span>
          )}
          <div style={{ marginLeft: 'auto', display: 'flex', gap: 8 }}>
            <button onClick={resetPrefs} style={btnStyle} title="Réinitialiser">
              <RotateCcw size={15} strokeWidth={2} />
            </button>
            <button onClick={() => fgRef.current?.zoomToFit(400)} style={btnStyle} title="Centrer">
              <RefreshCw size={15} strokeWidth={2} />
            </button>
            <button onClick={onClose} style={{ ...btnStyle, color: '#ef4444' }}>
              <X size={16} strokeWidth={2.5} />
            </button>
          </div>
        </div>

        {/* Body */}
        <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
          {/* Graph canvas */}
          <div ref={canvasRef} style={{ flex: 1, minWidth: 0, position: 'relative', background: '#f8fafc' }}>
            {loading && (
              <div style={centerStyle}>
                <div style={{ fontSize: 13, color: '#64748b' }}>Chargement du graphe...</div>
              </div>
            )}
            {error && (
              <div style={centerStyle}>
                <div style={{ fontSize: 13, color: '#dc2626' }}>{error}</div>
              </div>
            )}
            {!loading && !error && graph && (
              <ForceGraph2D
                ref={fgRef}
                graphData={graphData}
                nodeLabel={n => n.label}
                nodeColor={n => n.color}
                nodeRelSize={8}
                linkColor={() => '#94a3b8'}
                linkWidth={1.5}
                linkDirectionalArrowLength={6}
                linkDirectionalArrowRelPos={1}
                linkLabel={l => l.fk_column ? `${l.fk_column} → ${l.ref_column}` : ''}
                onNodeClick={n => setSelected(n.id === selected ? null : n.id)}
                onNodeDragEnd={handleNodeDragEnd}
                nodePointerAreaPaint={(node, color, ctx) => {
                  ctx.fillStyle = color
                  ctx.beginPath()
                  ctx.arc(node.x, node.y, node.radius || 10, 0, 2 * Math.PI)
                  ctx.fill()
                }}
                nodeCanvasObject={(node, ctx, globalScale) => {
                  const r = node.radius || 10
                  // circle
                  ctx.beginPath()
                  ctx.arc(node.x, node.y, r, 0, 2 * Math.PI)
                  ctx.fillStyle = node.color
                  ctx.fill()
                  if (node.id === selected) {
                    ctx.strokeStyle = '#0f172a'
                    ctx.lineWidth = 2.5 / globalScale
                    ctx.stroke()
                  }
                  // label
                  const fontSize = Math.max(4, 12 / globalScale)
                  ctx.font = `600 ${fontSize}px Inter, sans-serif`
                  ctx.fillStyle = '#0f172a'
                  ctx.textAlign = 'center'
                  ctx.textBaseline = 'middle'
                  ctx.fillText(node.label, node.x, node.y + r + fontSize)
                }}
                cooldownTicks={100}
                onEngineStop={() => fgRef.current?.zoomToFit(400)}
                width={canvasSize.w || undefined}
                height={canvasSize.h || undefined}
              />
            )}
          </div>

          {/* Side panel */}
          <div style={{
            width: 260, borderLeft: '1px solid #e2e8f0',
            display: 'flex', flexDirection: 'column', overflow: 'hidden', background: '#fff',
          }}>
            {/* Node list */}
            <div style={{ padding: '12px 14px', borderBottom: '1px solid #e2e8f0', flexShrink: 0 }}>
              <div style={sectionLabel}>Tables</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 4, maxHeight: 220, overflowY: 'auto' }}>
                {graph?.nodes.map(n => {
                  const hidden = getNodePref(n.id, 'hidden', false)
                  const color  = getNodePref(n.id, 'color', DEFAULT_COLORS[0])
                  const alias  = getNodePref(n.id, 'alias', n.label)
                  return (
                    <div
                      key={n.id}
                      onClick={() => setSelected(n.id === selected ? null : n.id)}
                      style={{
                        display: 'flex', alignItems: 'center', gap: 8,
                        padding: '6px 8px', borderRadius: 6, cursor: 'pointer',
                        background: selected === n.id ? '#eff6ff' : 'transparent',
                        opacity: hidden ? .4 : 1,
                        transition: 'all .1s',
                      }}
                    >
                      <div style={{ width: 10, height: 10, borderRadius: '50%', background: color, flexShrink: 0 }} />
                      <span style={{ flex: 1, fontSize: 12, fontWeight: 500, color: '#0f172a', fontFamily: 'Consolas, monospace' }}>{alias}</span>
                      <button
                        onClick={e => { e.stopPropagation(); setPref(n.id, 'hidden', !hidden) }}
                        style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#94a3b8', padding: 2, display: 'flex' }}
                      >
                        {hidden ? <EyeOff size={13} /> : <Eye size={13} />}
                      </button>
                    </div>
                  )
                })}
              </div>
            </div>

            {/* Node editor */}
            <div style={{ flex: 1, padding: '12px 14px', overflowY: 'auto' }}>
              {selectedNode ? (
                <>
                  <div style={sectionLabel}>Personnaliser · <span style={{ fontFamily: 'Consolas, monospace' }}>{selectedNode.id}</span></div>

                  <div style={{ marginBottom: 14 }}>
                    <label style={fieldLabel}>Alias affiché</label>
                    <input
                      style={inputStyle}
                      value={getNodePref(selectedNode.id, 'alias', selectedNode.label)}
                      onChange={e => setPref(selectedNode.id, 'alias', e.target.value)}
                      placeholder={selectedNode.label}
                    />
                  </div>

                  <div style={{ marginBottom: 14 }}>
                    <label style={fieldLabel}>Couleur</label>
                    <ColorPicker
                      value={getNodePref(selectedNode.id, 'color', DEFAULT_COLORS[0])}
                      onChange={c => setPref(selectedNode.id, 'color', c)}
                    />
                  </div>

                  <div style={{ marginBottom: 14 }}>
                    <label style={fieldLabel}>
                      Taille · <span style={{ fontWeight: 400, color: '#64748b' }}>{getNodePref(selectedNode.id, 'radius', 10)}px</span>
                    </label>
                    <input
                      type="range" min={5} max={30} step={1}
                      value={getNodePref(selectedNode.id, 'radius', 10)}
                      onChange={e => setPref(selectedNode.id, 'radius', Number(e.target.value))}
                      style={{ width: '100%', accentColor: getNodePref(selectedNode.id, 'color', DEFAULT_COLORS[0]) }}
                    />
                  </div>

                  <div style={{ marginBottom: 14 }}>
                    <label style={fieldLabel}>Colonnes ({selectedNode.col_count})</label>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 3, maxHeight: 180, overflowY: 'auto' }}>
                      {(selectedNode.columns || []).map((c, i) => (
                        <div key={i} style={{ display: 'flex', gap: 6, fontSize: 11, padding: '3px 0', borderBottom: '1px solid #f1f5f9' }}>
                          <span style={{ fontFamily: 'Consolas, monospace', color: '#0f172a', flex: 1 }}>{c.name}</span>
                          <span style={{ color: '#94a3b8' }}>{c.type}</span>
                          {c.pk && <span style={{ color: '#2563eb', fontWeight: 700 }}>PK</span>}
                        </div>
                      ))}
                    </div>
                  </div>

                  <div style={{ marginBottom: 8 }}>
                    <label style={fieldLabel}>Lignes</label>
                    <div style={{ fontSize: 13, fontWeight: 700, color: '#2563eb' }}>{selectedNode.row_count?.toLocaleString() || 0}</div>
                  </div>
                </>
              ) : (
                <div style={{ color: '#94a3b8', fontSize: 12, textAlign: 'center', marginTop: 40 }}>
                  Cliquez sur un nœud pour le personnaliser
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

const btnStyle = {
  background: 'none', border: '1px solid #e2e8f0', borderRadius: 7,
  padding: '6px 8px', cursor: 'pointer', color: '#475569',
  display: 'flex', alignItems: 'center', transition: 'all .15s',
}

const centerStyle = {
  position: 'absolute', inset: 0,
  display: 'flex', alignItems: 'center', justifyContent: 'center',
}

const sectionLabel = {
  fontSize: 10, fontWeight: 700, color: '#94a3b8',
  textTransform: 'uppercase', letterSpacing: '.07em', marginBottom: 8,
}

const fieldLabel = {
  display: 'block', fontSize: 11, fontWeight: 700,
  color: '#475569', textTransform: 'uppercase',
  letterSpacing: '.05em', marginBottom: 6,
}

const inputStyle = {
  width: '100%', background: '#f8fafc', border: '1.5px solid #e2e8f0',
  borderRadius: 6, padding: '7px 10px', fontSize: 12,
  fontFamily: 'inherit', outline: 'none', color: '#0f172a',
}
