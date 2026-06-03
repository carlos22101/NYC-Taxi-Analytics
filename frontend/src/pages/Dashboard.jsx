import { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, LineChart, Line } from 'recharts'
import { olap } from '../services/api'

const StatCard = ({ label, value, sub }) => (
  <div className="bg-taxi-card border border-taxi-border rounded-xl p-5">
    <p className="text-xs text-gray-400 uppercase tracking-wider mb-1">{label}</p>
    <p className="text-2xl font-bold font-display text-white">{value}</p>
    {sub && <p className="text-xs text-gray-500 mt-1">{sub}</p>}
  </div>
)

export default function Dashboard() {
  const [summary,  setSummary]  = useState(null)
  const [boroughs, setBoroughs] = useState([])
  const [hourly,   setHourly]   = useState([])
  const [loading,  setLoading]  = useState(true)

  useEffect(() => {
    Promise.all([
      olap.summary(),
      olap.rollupBorough(),
      olap.hourlyTrend(),
    ]).then(([s, b, h]) => {
      setSummary(s.data)
      setBoroughs(b.data)
      setHourly(h.data)
    }).finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div className="flex items-center justify-center h-64">
      <p className="text-gray-400">Cargando datos del warehouse...</p>
    </div>
  )

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold font-display mb-1">Dashboard</h2>
        <p className="text-gray-400 text-sm">Resumen general del warehouse NYC Taxi 2023</p>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard label="Total viajes"    value={summary?.total_trips?.toLocaleString()}
                  sub="enero 2023 (muestra)" />
        <StatCard label="Tarifa promedio" value={`$${summary?.avg_fare}`}
                  sub={`RMSE modelo: ~$3`} />
        <StatCard label="Distancia prom." value={`${summary?.avg_distance} mi`} />
        <StatCard label="Propina generosa" value={`${summary?.pct_generous_tip}%`}
                  sub="≥ 20% del fare" />
      </div>

      {/* Gráficas */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Ingresos por Borough */}
        <div className="bg-taxi-card border border-taxi-border rounded-xl p-5">
          <h3 className="font-semibold mb-4 text-sm text-gray-300 uppercase tracking-wider">
            Ingresos por Borough (Roll-up)
          </h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={boroughs}>
              <XAxis dataKey="pickup_borough" tick={{ fill: '#9CA3AF', fontSize: 11 }} />
              <YAxis tick={{ fill: '#9CA3AF', fontSize: 11 }}
                     tickFormatter={v => `$${(v/1000).toFixed(0)}k`} />
              <Tooltip
                contentStyle={{ background: '#111827', border: '1px solid #1F2937' }}
                formatter={v => [`$${v.toLocaleString()}`, 'Ingresos']}
              />
              <Bar dataKey="total_revenue" fill="#F7C948" radius={[4,4,0,0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Tendencia por hora */}
        <div className="bg-taxi-card border border-taxi-border rounded-xl p-5">
          <h3 className="font-semibold mb-4 text-sm text-gray-300 uppercase tracking-wider">
            Viajes por hora del día
          </h3>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={hourly}>
              <XAxis dataKey="pickup_hour" tick={{ fill: '#9CA3AF', fontSize: 11 }}
                     tickFormatter={h => `${h}h`} />
              <YAxis tick={{ fill: '#9CA3AF', fontSize: 11 }} />
              <Tooltip
                contentStyle={{ background: '#111827', border: '1px solid #1F2937' }}
              />
              <Line type="monotone" dataKey="trips" stroke="#3B82F6"
                    strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Tabla borough */}
      <div className="bg-taxi-card border border-taxi-border rounded-xl p-5">
        <h3 className="font-semibold mb-4 text-sm text-gray-300 uppercase tracking-wider">
          Detalle por Borough
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 border-b border-taxi-border">
                {['Borough','Viajes','Ingresos totales','Tarifa prom.','Distancia prom.'].map(h => (
                  <th key={h} className="text-left py-2 pr-4 font-medium">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {boroughs.map(b => (
                <tr key={b.pickup_borough}
                    className="border-b border-taxi-border/50 hover:bg-white/5 transition-colors">
                  <td className="py-2 pr-4 font-medium text-taxi-yellow">{b.pickup_borough}</td>
                  <td className="py-2 pr-4">{b.trips?.toLocaleString()}</td>
                  <td className="py-2 pr-4">${b.total_revenue?.toLocaleString()}</td>
                  <td className="py-2 pr-4">${b.avg_fare}</td>
                  <td className="py-2 pr-4">{b.avg_distance} mi</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
