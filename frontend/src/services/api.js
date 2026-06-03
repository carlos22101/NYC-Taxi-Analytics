// src/services/api.js
import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export const olap = {
  summary:        () => api.get('/olap/summary'),
  rollupBorough:  () => api.get('/olap/rollup/borough'),
  drilldown:      (borough) => api.get(`/olap/drilldown/borough/${encodeURIComponent(borough)}`),
  slice:          (timeOfDay) => api.get(`/olap/slice/time-of-day/${timeOfDay}`),
  dice:           (params) => api.get('/olap/dice', { params }),
  cube:           () => api.get('/olap/cube'),
  pivotRevenue:   () => api.get('/olap/pivot/revenue'),
  hourlyTrend:    () => api.get('/olap/trend/hourly'),
}

export const ml = {
  status:   () => api.get('/predict/status'),
  metrics:  () => api.get('/predict/metrics'),
  fare:     (trip) => api.post('/predict/fare',  trip),
  tip:      (trip) => api.post('/predict/tip',   trip),
}
