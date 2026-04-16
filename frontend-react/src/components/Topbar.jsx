import { useLocation } from 'react-router-dom'

const TITLES = {
  '/data':   ['Source de données', 'Connexion et ingestion'],
  '/chat':   ['Chat',              'Requêtes en langage naturel'],
  '/schema': ['Schéma',           'Structure détectée'],
}

export default function Topbar({ pipelineInfo }) {
  const { pathname } = useLocation()
  const [title, sub] = TITLES[pathname] || ['AI-Powered Data Analyzer', '']

  return (
    <header className="topbar">
      <span className="topbar-title">{title}</span>
      {sub && <><span className="topbar-sep">/</span><span className="topbar-sub">{sub}</span></>}
      <div className="topbar-right">
        {pipelineInfo && (
          <div className="status-dot ok">
            <span className="dot" />
            Pipeline actif
          </div>
        )}
      </div>
    </header>
  )
}
