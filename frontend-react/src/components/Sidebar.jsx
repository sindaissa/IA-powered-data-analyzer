import { NavLink } from 'react-router-dom'
import { Database, MessageSquare, LayoutGrid } from 'lucide-react'

const NAV = [
  { to: '/data',   Icon: Database,      label: 'Source de données' },
  { to: '/chat',   Icon: MessageSquare, label: 'Chat'              },
  { to: '/schema', Icon: LayoutGrid,    label: 'Schéma'            },
]

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="nav-label">Navigation</div>
      {NAV.map(({ to, Icon, label }) => (
        <NavLink
          key={to}
          to={to}
          className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
        >
          <Icon size={16} strokeWidth={2} />
          {label}
        </NavLink>
      ))}
    </aside>
  )
}
