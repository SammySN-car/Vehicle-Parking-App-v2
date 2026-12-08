import axios from 'axios'
import router from './router'
import { clearSession, session } from './session'

// One client for the whole app; the API address comes from VITE_API_URL when set.
const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:5000' })

api.interceptors.request.use((config) => {
  const { token } = session()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    // An expired or invalid token sends the person back to sign in.
    const status = error.response?.status
    if ((status === 401 || status === 422) && session().token) {
      clearSession()
      router.push({ name: 'login', query: { expired: '1' } })
    }
    return Promise.reject(error)
  },
)

export function errorMessage(err, fallback = 'Something went wrong. Try again.') {
  return err?.response?.data?.message || (err?.response ? fallback : 'Cannot reach the server. Is the API running?')
}

export default api
