import { LayoutGrid } from 'lucide-react'
import MetricsRow from '../components/ui/MetricsRow'

export default function Schema({ pipelineInfo }) {
  if (!pipelineInfo) {
    return (
      <div className="empty-state">
        <div className="empty-icon"><LayoutGrid size={22} strokeWidth={1.4} /></div>
        <div className="empty-title">Aucun schéma disponible</div>
        <div className="empty-sub">Lancez le pipeline depuis la page Source de données.</div>
      </div>
    )
  }

  const neo4j  = pipelineInfo?.neo4j  || {}
  const qdrant = pipelineInfo?.qdrant || {}
  const tables = pipelineInfo?.tables || []

  return (
    <div>
      <MetricsRow metrics={[
        { val: neo4j.tables    || 0, label: 'Tables'     },
        { val: neo4j.columns   || 0, label: 'Colonnes'   },
        { val: neo4j.relations || 0, label: 'Relations'  },
        { val: qdrant.schema_count || 0, label: 'Embeddings' },
      ]} />

      {tables.length > 0 && (
        <div className="card" style={{ marginTop: 16 }}>
          <div className="section-title">Tables</div>
          <div className="tables-grid">
            {tables.map(t => <span key={t} className="table-tag">{t}</span>)}
          </div>
        </div>
      )}

      <div className="grid-2" style={{ marginTop: 12 }}>
        <div className="card">
          <div className="section-title">Neo4j</div>
          {[
            { k: 'Nœuds Table',  v: neo4j.tables    || 0 },
            { k: 'Nœuds Column', v: neo4j.columns   || 0 },
            { k: 'Relations FK', v: neo4j.relations || 0 },
          ].map(({ k, v }) => (
            <div key={k} style={{ display: 'flex', justifyContent: 'space-between', padding: '7px 0', borderBottom: '1px solid var(--border)', fontSize: 12.5 }}>
              <span style={{ color: 'var(--text-2)' }}>{k}</span>
              <span style={{ fontWeight: 700, fontVariantNumeric: 'tabular-nums' }}>{v}</span>
            </div>
          ))}
        </div>

        <div className="card">
          <div className="section-title">Qdrant</div>
          {[
            { k: 'Collection', v: 'schema_metadata'       },
            { k: 'Vecteurs',   v: qdrant.schema_count || 0 },
            { k: 'Modèle',     v: 'multilingual-e5-base'  },
          ].map(({ k, v }) => (
            <div key={k} style={{ display: 'flex', justifyContent: 'space-between', padding: '7px 0', borderBottom: '1px solid var(--border)', fontSize: 12.5 }}>
              <span style={{ color: 'var(--text-2)' }}>{k}</span>
              <span style={{ fontWeight: 700, fontFamily: typeof v === 'string' && v.includes('-') ? 'Consolas, monospace' : 'inherit', fontSize: 12 }}>{v}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="card" style={{ marginTop: 12 }}>
        <div className="section-title">Pipeline</div>
        <div className="step-flow">
          {['Connexion', 'Schéma', 'Neo4j', 'Qdrant', 'Prêt'].map((s, i, arr) => (
            <>
              <span key={s} className="step">{s}</span>
              {i < arr.length - 1 && <span key={s + '->'} className="step-arrow">→</span>}
            </>
          ))}
        </div>
      </div>
    </div>
  )
}
