import { useEffect, useState } from 'react'
import { ml } from '../services/api'

const MetricCard = ({ label, value, sub, color = 'text-white' }) => (
  <div className="bg-taxi-dark rounded-lg p-4">
    <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">{label}</p>
    <p className={`text-xl font-bold font-display ${color}`}>{value}</p>
    {sub && <p className="text-xs text-gray-600 mt-1">{sub}</p>}
  </div>
)

export default function ModelMetrics() {
  const [metrics, setMetrics] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    ml.metrics().then(r => setMetrics(r.data)).finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div className="flex items-center justify-center h-64">
      <p className="text-gray-400">Cargando métricas...</p>
    </div>
  )

  if (!metrics) return (
    <div className="bg-taxi-card border border-taxi-border rounded-xl p-8 text-center">
      <p className="text-gray-400 mb-2">Modelos no encontrados</p>
      <code className="text-taxi-yellow text-sm">python models/train.py</code>
    </div>
  )

  const reg = metrics.regression
  const tree = metrics.classification.tree
  const lr   = metrics.classification.lr

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h2 className="text-2xl font-bold font-display mb-1">Métricas de Modelos</h2>
        <p className="text-gray-400 text-sm">Evaluación honesta con validación cruzada 5-fold</p>
      </div>

      {/* Regresión */}
      <div className="bg-taxi-card border border-taxi-border rounded-xl p-6">
        <div className="flex items-center gap-3 mb-5">
          <span className="text-2xl">📈</span>
          <div>
            <h3 className="font-semibold">Regresión — {reg.name}</h3>
            <p className="text-xs text-gray-400">Target: {reg.target}</p>
          </div>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
          <MetricCard label="R² CV-5"    value={reg.r2_cv}
                      sub={`± ${reg.r2_cv_std}`}   color="text-taxi-yellow" />
          <MetricCard label="R² Test"    value={reg.r2_test}  color="text-taxi-yellow" />
          <MetricCard label="RMSE CV-5"  value={`$${reg.rmse_cv}`}
                      sub="Error promedio"          color="text-blue-400" />
          <MetricCard label="RMSE Test"  value={`$${reg.rmse_test}`} color="text-blue-400" />
        </div>
        <div className="bg-taxi-dark rounded-lg p-4 text-sm space-y-1">
          <p className="text-gray-400">
            <span className="text-white font-medium">Alpha óptimo:</span>{' '}
            {reg.alpha} (seleccionado por RidgeCV con CV-5)
          </p>
          <p className="text-gray-400">
            <span className="text-white font-medium">Rango de fare_amount:</span>{' '}
            ${reg.fare_range.min} — ${reg.fare_range.max} (media ${reg.fare_range.mean?.toFixed(2)})
          </p>
          <p className="text-gray-400">
            <span className="text-white font-medium">Interpretación:</span>{' '}
            RMSE de ${reg.rmse_test} sobre un rango de $
            {(reg.fare_range.max - reg.fare_range.min).toFixed(0)} —{' '}
            error relativo ~{((reg.rmse_test / reg.fare_range.max) * 100).toFixed(1)}%
          </p>
        </div>
      </div>

      {/* Clasificación */}
      <div className="bg-taxi-card border border-taxi-border rounded-xl p-6">
        <div className="flex items-center gap-3 mb-5">
          <span className="text-2xl">🎯</span>
          <div>
            <h3 className="font-semibold">Clasificación — Propina generosa ≥ 20%</h3>
            <p className="text-xs text-gray-400">Comparación de dos modelos</p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
          {/* Árbol */}
          <div className="border border-taxi-border rounded-xl p-4">
            <h4 className="font-medium mb-3 flex items-center gap-2">
              🌲 {tree.name}
            </h4>
            <div className="grid grid-cols-3 gap-2">
              <MetricCard label="F1 CV-5"   value={tree.f1_cv}  color="text-green-400" />
              <MetricCard label="AUC CV-5"  value={tree.auc_cv} color="text-green-400" />
              <MetricCard label="AUC Test"  value={tree.auc_test} color="text-green-400" />
            </div>
          </div>

          {/* Logística */}
          <div className="border border-taxi-border rounded-xl p-4">
            <h4 className="font-medium mb-3 flex items-center gap-2">
              📊 {lr.name}
            </h4>
            <div className="grid grid-cols-3 gap-2">
              <MetricCard label="F1 CV-5"   value={lr.f1_cv}  color="text-blue-400" />
              <MetricCard label="AUC CV-5"  value={lr.auc_cv} color="text-blue-400" />
              <MetricCard label="AUC Test"  value={lr.auc_test} color="text-blue-400" />
            </div>
          </div>
        </div>

        {/* Comparación */}
        <div className="bg-taxi-dark rounded-lg p-4 text-sm space-y-2">
          <p className="font-medium text-taxi-yellow">
            Ganador: {lr.auc_test >= tree.auc_test ? lr.name : tree.name}
            {' '}(AUC {Math.max(lr.auc_test, tree.auc_test)})
          </p>
          <p className="text-gray-400">
            Solo se modelan viajes pagados con tarjeta de crédito: los de efectivo
            tienen propina=0 por definición y agregarlos haría trivial la clasificación.
          </p>
          <p className="text-gray-400">
            Se usa ROC-AUC como métrica principal porque el dataset puede estar
            desbalanceado entre viajes generosos y no generosos.
          </p>
        </div>
      </div>

      {/* Limitaciones honestas */}
      <div className="bg-taxi-card border border-red-900/30 rounded-xl p-6">
        <h3 className="font-semibold text-red-400 mb-3">⚠️ Limitaciones del modelo</h3>
        <ul className="space-y-2 text-sm text-gray-400">
          <li>• El modelo de regresión fue entrenado sobre enero 2023 — puede no generalizar bien a otras épocas del año (navidades, verano)</li>
          <li>• La clasificación de propina solo aplica a pagos con tarjeta; el modelo no es útil para viajes en efectivo</li>
          <li>• Las zonas poco frecuentes (fuera del top 50) se agrupan como "Unknown" — predicciones menos confiables ahí</li>
          <li>• No se incluyó weather data ni eventos especiales (partidos, conciertos) que sí afectan tarifas</li>
        </ul>
      </div>
    </div>
  )
}
