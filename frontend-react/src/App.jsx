import { useState } from 'react'
import { Routes, Route, Navigate, useLocation } from 'react-router-dom'
import Sidebar from './components/Sidebar'
import Header from './components/Header'
import DataSource from './pages/DataSource'
import Chat from './pages/Chat'
import Schema from './pages/Schema'

const TITLES = {
  '/data':   'Source de données',
  '/chat':   'Chat',
  '/schema': 'Schéma',
}

function Inner({ pipelineInfo, setPipelineInfo }) {
  const { pathname } = useLocation()
  return (
    <div className="layout">
      <Header title={TITLES[pathname] || ''} pipelineInfo={pipelineInfo} />
      <div className="layout-body">
        <Sidebar />
        <main className="main">
          <Routes>
            <Route path="/" element={<Navigate to="/data" replace />} />
            <Route path="/data"   element={<DataSource onPipelineDone={setPipelineInfo} />} />
            <Route path="/chat"   element={<Chat pipelineReady={!!pipelineInfo} />} />
            <Route path="/schema" element={<Schema pipelineInfo={pipelineInfo} />} />
          </Routes>
        </main>
      </div>
    </div>
  )
}

export default function App() {
  const [pipelineInfo, setPipelineInfo] = useState(null)
  return <Inner pipelineInfo={pipelineInfo} setPipelineInfo={setPipelineInfo} />
}
