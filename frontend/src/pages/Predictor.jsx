import { useState } from 'react'
import { ml } from '../services/api'

const BOROUGHS    = ['Manhattan','Brooklyn','Queens','Bronx','Staten Island','EWR']
const TIME_OF_DAY = ['Morning','Afternoon','Evening','Night']
const DAYS        = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
const PAYMENTS    = ['Credit card','Cash','No charge']

const defaultTrip = {
  trip_distance:     3.5,
  passenger_count:   1,
  trip_duration_min: 12,
  pickup_hour:       14,
  pickup_borough:    'Manhattan',
  dropoff_borough:   'Brooklyn',
  time_of_day:       'Afternoon',
  day_of_week:       'Friday',
  payment_desc:      'Credit card',
}

const Field = ({ label, children }) => (
  <div>
    <label className="text-xs text-gray-400 block mb-1">{label}</label>
    {children}
  </div>
)

const inputCls = "w-full bg-taxi-dark border border-taxi-border rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-taxi-accent"
const selectCls = inputCls

export default function Predictor() {
  const [trip,    setTrip]    = useState(defaultTrip)
  const [fare,    setFare]    = useState(null)
  const [tip,     setTip]     = useState(null)
  const [loading, setLoading] = useState(false)

  const set = (k, v) => setTrip(t => ({ ...t, [k]: v }))

  const predict = async () => {
    setLoading(true)
    try {
      const [f, t] = await Promise.all([ml.fare(trip), ml.tip(trip)])
      setFare(f.data)
      setTip(t.data)
    } catch (e) {
      alert('Error: ' + (e.response?.data?.detail || e.message))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h2 className="text-2xl font-bold font-display mb-1">Predictor en vivo</h2>
        <p className="text-gray-400 text-sm">Ingresa los datos del viaje y obtén predicciones en tiempo real</p>
      </div>

      {/* Formulario */}
      <div className="bg-taxi-card border border-taxi-border rounded-xl p-6">
        <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wider mb-5">
          Datos del viaje
        </h3>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
          <Field label="Distancia (millas)">
            <input type="number" step="0.1" value={trip.trip_distance}
              onChange={e => set('trip_distance', parseFloat(e.target.value))}
              className={inputCls} />
          </Field>
          <Field label="Pasajeros">
            <input type="number" min="1" max="6" value={trip.passenger_count}
              onChange={e => set('passenger_count', parseInt(e.target.value))}
              className={inputCls} />
          </Field>
          <Field label="Duración (minutos)">
            <input type="number" step="0.5" value={trip.trip_duration_min}
              onChange={e => set('trip_duration_min', parseFloat(e.target.value))}
              className={inputCls} />
          </Field>
          <Field label="Hora de salida (0-23)">
            <input type="number" min="0" max="23" value={trip.pickup_hour}
              onChange={e => set('pickup_hour', parseInt(e.target.value))}
              className={inputCls} />
          </Field>
          <Field label="Borough origen">
            <select value={trip.pickup_borough}
              onChange={e => set('pickup_borough', e.target.value)} className={selectCls}>
              {BOROUGHS.map(b => <option key={b}>{b}</option>)}
            </select>
          </Field>
          <Field label="Borough destino">
            <select value={trip.dropoff_borough}
              onChange={e => set('dropoff_borough', e.target.value)} className={selectCls}>
              {BOROUGHS.map(b => <option key={b}>{b}</option>)}
            </select>
          </Field>
          <Field label="Franja horaria">
            <select value={trip.time_of_day}
              onChange={e => set('time_of_day', e.target.value)} className={selectCls}>
              {TIME_OF_DAY.map(t => <option key={t}>{t}</option>)}
            </select>
          </Field>
          <Field label="Día de la semana">
            <select value={trip.day_of_week}
              onChange={e => set('day_of_week', e.target.value)} className={selectCls}>
              {DAYS.map(d => <option key={d}>{d}</option>)}
            </select>
          </Field>
          <Field label="Método de pago">
            <select value={trip.payment_desc}
              onChange={e => set('payment_desc', e.target.value)} className={selectCls}>
              {PAYMENTS.map(p => <option key={p}>{p}</option>)}
            </select>
          </Field>
        </div>

        <button onClick={predict} disabled={loading}
          className="mt-6 w-full py-3 bg-taxi-yellow text-taxi-dark font-bold rounded-lg
                     hover:bg-yellow-300 transition-colors disabled:opacity-50">
          {loading ? 'Prediciendo...' : '🚕 Predecir tarifa y propina'}
        </button>
      </div>

      {/* Resultados */}
      {fare && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Regresión */}
          <div className="bg-taxi-card border border-taxi-border rounded-xl p-6">
            <h3 className="text-sm text-gray-400 uppercase tracking-wider mb-4">
              Tarifa estimada (Ridge Regression)
            </h3>
            <p className="text-5xl font-bold font-display text-taxi-yellow">
              ${fare.predicted_fare}
            </p>
            <div className="mt-4 space-y-1 text-xs text-gray-500">
              <p>Modelo: {fare.model}</p>
              <p>Alpha: {fare.alpha} | R² test: {fare.r2_test} | RMSE: ${fare.rmse_test}</p>
            </div>
          </div>

          {/* Clasificación */}
          {tip && (
            <div className="bg-taxi-card border border-taxi-border rounded-xl p-6">
              <h3 className="text-sm text-gray-400 uppercase tracking-wider mb-4">
                Propina generosa ≥ 20% (Clasificación)
              </h3>
              <div className="space-y-3">
                {[
                  { key: 'decision_tree',       label: 'Árbol de Decisión' },
                  { key: 'logistic_regression', label: 'Reg. Logística' },
                ].map(({ key, label }) => {
                  const m = tip[key]
                  const isGen = m.label === 'Generosa'
                  return (
                    <div key={key} className="flex items-center justify-between
                                              bg-taxi-dark rounded-lg p-3">
                      <div>
                        <p className="text-sm font-medium">{label}</p>
                        <p className="text-xs text-gray-500">
                          P={m.probability} | AUC={m.auc_test}
                        </p>
                      </div>
                      <span className={`px-3 py-1 rounded-full text-xs font-bold
                        ${isGen ? 'bg-green-900 text-green-300' : 'bg-red-900 text-red-300'}`}>
                        {m.label}
                      </span>
                    </div>
                  )
                })}
                <div className="border-t border-taxi-border pt-3 flex justify-between items-center">
                  <span className="text-sm text-gray-400">Consenso:</span>
                  <span className={`font-bold ${tip.consensus === 'Generosa'
                    ? 'text-green-400' : 'text-red-400'}`}>
                    {tip.consensus}
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
