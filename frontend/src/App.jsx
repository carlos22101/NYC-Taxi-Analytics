import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import OLAPExplorer from './pages/OLAPExplorer'
import Predictor from './pages/Predictor'
import ModelMetrics from './pages/ModelMetrics'

const NAV = [
  { to: '/',        label: '📊 Dashboard'   },
  { to: '/olap',    label: '🧊 OLAP'        },
  { to: '/predict', label: '🤖 Predictor'   },
  { to: '/metrics', label: '📈 Métricas'    },
]

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen flex flex-col">
        {/* Header */}
        <header className="border-b border-taxi-border px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-2xl">🚕</span>
            <div>
              <h1 className="font-display font-bold text-xl text-white">NYC Taxi Analytics</h1>
              <p className="text-xs text-gray-400">Minería de Datos · UPCh 2026A</p>
            </div>
          </div>
          <nav className="flex gap-1">
            {NAV.map(({ to, label }) => (
              <NavLink
                key={to} to={to} end={to === '/'}
                className={({ isActive }) =>
                  `px-4 py-2 rounded-lg text-sm font-medium transition-colors
                   ${isActive
                     ? 'bg-taxi-yellow text-taxi-dark'
                     : 'text-gray-400 hover:text-white hover:bg-taxi-card'}`
                }
              >
                {label}
              </NavLink>
            ))}
          </nav>
        </header>

        {/* Content */}
        <main className="flex-1 p-6">
          <Routes>
            <Route path="/"        element={<Dashboard />}    />
            <Route path="/olap"    element={<OLAPExplorer />} />
            <Route path="/predict" element={<Predictor />}    />
            <Route path="/metrics" element={<ModelMetrics />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
