import { useState } from 'react'
import { Share2 } from 'lucide-react'
import TalanLogo from './TalanLogo'
import GraphModal from './GraphModal'

export default function Header({ title, pipelineInfo }) {
  const [showGraph, setShowGraph] = useState(false)

  return (
    <>
      <header className="header">
        <div className="header-accent">
          <span style={{ background: '#005baa' }} />
          <span style={{ background: '#8a9b1a' }} />
          <span style={{ background: '#d4006a' }} />
          <span style={{ background: '#005baa' }} />
        </div>

        <div className="header-brand">
          <TalanLogo height={50} />
          <div className="header-divider" />
          <span className="header-title">AI-Powered Data Analyzer</span>
        </div>

        {title && (
          <>
            <div className="header-sep" />
            <span className="header-page">{title}</span>
          </>
        )}

        <div className="header-right">
          {pipelineInfo && (
            <>
              <div className="badge ok">
                <span className="dot" />
                Pipeline actif
              </div>
              <button
                className="graph-btn"
                onClick={() => setShowGraph(true)}
                title="Knowledge Graph"
              >
                <Share2 size={15} strokeWidth={2} />
                Knowledge Graph
              </button>
            </>
          )}
          <div className="header-talan-dots">
            <span style={{ background: '#005baa' }} />
            <span style={{ background: '#8a9b1a' }} />
            <span style={{ background: '#d4006a' }} />
          </div>
        </div>
      </header>

      {showGraph && <GraphModal onClose={() => setShowGraph(false)} />}
    </>
  )
}
