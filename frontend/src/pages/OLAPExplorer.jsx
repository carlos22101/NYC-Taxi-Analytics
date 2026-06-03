import { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { olap } from '../services/api'

const BOROUGHS    = ['Manhattan','Brooklyn','Queens','Bronx','Staten Island','EWR']
const TIME_OF_DAY = ['Morning','Afternoon','Evening','Night']
const PAYMENTS    = ['Credit card','Cash']

export default function OLAPExplorer() {
  const [op,       setOp]       = useState('rollup')
  const [borough,  setBorough]  = useState('Manhattan')
  const [tod,      setTod]      = useState('Morning')
  const [payment,  setPayment]  = useState('Credit card')
  const [data,     setData]     = useState([])
  const [loading,  setLoading]  = useState(false)

  const run = () => {
    setLoading(true)
    let req
    if      (op === 'rollup')    req = olap.rollupBorough()
    else if (op === 'drilldown') req = olap.drilldown(borough)
    else if (op === 'slice')     req = olap.slice(tod)
    else if (op === 'dice')      req = olap.dice({ borough, time_of_day: tod, payment })
    else if (op === 'cube')      req = olap.cube()
    else if (op === 'pivot')     req = olap.pivotRevenue()

    req.then(r => setData(r.data)).finally(() => setLoading(false))
  }

  useEffect(() => { run() }, [op])

  const opDefs = {
    rollup:    { label: 'Roll-up',    desc: 'Agrega ingresos por borough (city → borough)' },
    drilldown: { label: 'Drill-down', desc: 'Detalle por hora dentro de un borough' },
    slice:     { label: 'Slice',      desc: 'Fija una franja horaria, analiza boroughs' },
    dice:      { label: 'Dice',       desc: 'Sub-cubo: borough + franja + pago' },
    cube:      { label: 'CUBE',       desc: 'Materialización CUBE(borough, time_of_day)' },
    pivot:     { label: 'PIVOT',      desc: 'Tabla cruzada borough × franja horaria' },
  }

  const barKey = op === 'rollup'    ? 'total_revenue'
               : op === 'drilldown' ? 'trips'
               : op === 'slice'     ? 'avg_fare'
               : op === 'dice'      ? 'trips'
               : op === 'cube'      ? 'total_revenue'
               : 'Morning'

  const xKey = op === 'rollup'    ? 'pickup_borough'
             : op === 'drilldown' ? 'pickup_hour'
             : op === 'slice'     ? 'pickup_borough'
             : op === 'dice'      ? 'day_of_week'
             : op === 'cube'      ? 'borough'
             : 'pickup_borough'

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold font-display mb-1">OLAP Explorer</h2>
        <p className="text-gray-400 text-sm">Operaciones sobre el warehouse DuckDB en vivo</p>
      </div>

      {/* Selector de operación */}
      <div className="flex flex-wrap gap-2">
        {Object.entries(opDefs).map(([k, v]) => (
          <button key={k} onClick={() => setOp(k)}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors
              ${op === k
                ? 'bg-taxi-yellow text-taxi-dark'
                : 'bg-taxi-card border border-taxi-border text-gray-300 hover:border-gray-500'}`}>
            {v.label}
          </button>
        ))}
      </div>

      {/* Descripción */}
      <div className="bg-taxi-card border border-taxi-border rounded-xl p-4">
        <p className="text-sm text-gray-300">
          <span className="text-taxi-yellow font-semibold">{opDefs[op].label}:</span>{' '}
          {opDefs[op].desc}
        </p>
      </div>

      {/* Controles contextuales */}
      <div className="flex flex-wrap gap-4">
        {['drilldown','dice'].includes(op) && (
          <div>
            <label className="text-xs text-gray-400 block mb-1">Borough</label>
            <select value={borough} onChange={e => setBorough(e.target.value)}
              className="bg-taxi-card border border-taxi-border rounded-lg px-3 py-2 text-sm text-white">
              {BOROUGHS.map(b => <option key={b}>{b}</option>)}
            </select>
          </div>
        )}
        {['slice','dice'].includes(op) && (
          <div>
            <label className="text-xs text-gray-400 block mb-1">Franja horaria</label>
            <select value={tod} onChange={e => setTod(e.target.value)}
              className="bg-taxi-card border border-taxi-border rounded-lg px-3 py-2 text-sm text-white">
              {TIME_OF_DAY.map(t => <option key={t}>{t}</option>)}
            </select>
          </div>
        )}
        {op === 'dice' && (
          <div>
            <label className="text-xs text-gray-400 block mb-1">Pago</label>
            <select value={payment} onChange={e => setPayment(e.target.value)}
              className="bg-taxi-card border border-taxi-border rounded-lg px-3 py-2 text-sm text-white">
              {PAYMENTS.map(p => <option key={p}>{p}</option>)}
            </select>
          </div>
        )}
        <div className="flex items-end">
          <button onClick={run}
            className="px-5 py-2 bg-taxi-accent hover:bg-blue-400 text-white rounded-lg text-sm font-medium transition-colors">
            {loading ? 'Ejecutando...' : 'Ejecutar'}
          </button>
        </div>
      </div>

      {/* Gráfica */}
      {op !== 'pivot' && data.length > 0 && (
        <div className="bg-taxi-card border border-taxi-border rounded-xl p-5">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={data.slice(0, 20)}>
              <XAxis dataKey={xKey} tick={{ fill: '#9CA3AF', fontSize: 11 }} />
              <YAxis tick={{ fill: '#9CA3AF', fontSize: 11 }} />
              <Tooltip contentStyle={{ background: '#111827', border: '1px solid #1F2937' }} />
              <Bar dataKey={barKey} fill="#F7C948" radius={[4,4,0,0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Tabla de resultados */}
      <div className="bg-taxi-card border border-taxi-border rounded-xl p-5">
        <h3 className="text-sm text-gray-400 uppercase tracking-wider mb-4">
          Resultado — {data.length} filas
        </h3>
        {data.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-taxi-border">
                  {Object.keys(data[0]).map(k => (
                    <th key={k} className="text-left py-2 pr-4 text-gray-400 font-medium">{k}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.slice(0, 15).map((row, i) => (
                  <tr key={i} className="border-b border-taxi-border/40 hover:bg-white/5">
                    {Object.values(row).map((v, j) => (
                      <td key={j} className="py-2 pr-4 text-gray-300">
                        {v === null ? <span className="text-gray-600">NULL</span> : String(v)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            {data.length > 15 && (
              <p className="text-xs text-gray-500 mt-2">Mostrando 15 de {data.length} filas</p>
            )}
          </div>
        ) : (
          <p className="text-gray-500 text-sm">Sin resultados</p>
        )}
      </div>
    </div>
  )
}
