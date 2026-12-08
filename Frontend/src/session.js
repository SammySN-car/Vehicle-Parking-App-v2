// The signed-in person, kept in localStorage under the keys the app has always used.
const KEYS = ['token', 'role', 'id', 'file_name']

export function session() {
  return {
    token: localStorage.getItem('token'),
    role: localStorage.getItem('role'),
    id: localStorage.getItem('id'),
  }
}

export function saveSession({ token, role, id }) {
  localStorage.setItem('token', token)
  localStorage.setItem('role', role)
  localStorage.setItem('id', id)
}

export function clearSession() {
  KEYS.forEach((key) => localStorage.removeItem(key))
}

export function homeFor(role) {
  return role === 'admin' ? '/admin/home' : '/user/home'
}

export function formatTime(value) {
  if (!value) return '—'
  const date = new Date(value.replace(' ', 'T'))
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString(undefined, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}

export function rupees(value) {
  if (value === null || value === undefined || value === '') return '—'
  return `₹${Number(value).toLocaleString('en-IN')}`
}
