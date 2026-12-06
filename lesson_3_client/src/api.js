// שכבת התקשורת עם שרת ה-FastAPI
const BASE_URL = '/api'
const TOKEN_KEY = 'token'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

// קריאה כללית לשרת: מוסיפה את הטוקן ומחזירה JSON או זורקת שגיאה עם הודעת השרת
export async function request(path, { method = 'GET', body } = {}) {
  const headers = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`

  const res = await fetch(BASE_URL + path, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })

  if (res.status === 401) setToken(null)
  if (res.status === 204) return null

  const data = await res.json().catch(() => null)
  if (!res.ok) {
    const detail = data?.detail
    const message = Array.isArray(detail)
      ? detail.map((d) => d.msg).join(', ') // שגיאות ולידציה של FastAPI
      : detail || `שגיאת שרת (${res.status})`
    throw new Error(message)
  }
  return data
}

// ---------- Auth ----------
export async function login(user_name, password) {
  const data = await request('/auth/login-json', {
    method: 'POST',
    body: { user_name, password },
  })
  setToken(data.access_token)
  return data
}

export const register = (user) => request('/auth/register', { method: 'POST', body: user })
export const getMe = () => request('/auth/me')
export const logout = () => setToken(null)

// ---------- Projects ----------
export const getProjects = () => request('/projects')
export const createProject = (project) => request('/projects', { method: 'POST', body: project })
export const deleteProject = (id) => request(`/projects/${id}`, { method: 'DELETE' })
export const getProject = (id) => request(`/projects/${id}`)
export const updateProject = (id,project ) => request(`/projects/${id}`, { method: 'PUT', body: project })
// ---------- Tasks ----------
export const getTasks = (params = {}) => {
  const query = new URLSearchParams(params).toString()
  return request(query ? `/tasks?${query}` : '/tasks')
}
export const createTask = (task) => request('/tasks', { method: 'POST', body: task })
export const updateTask = (id, task) => request(`/tasks/${id}`, { method: 'PUT', body: task })
export const deleteTask = (id) => request(`/tasks/${id}`, { method: 'DELETE' })

// ---------- Users ----------
export const getUsers = (params = {}) => {
  const query = new URLSearchParams(params).toString()
  return request(query ? `/users?${query}` : '/users')
}
export const deleteUser = (id) => request(`/users/${id}`, { method: 'DELETE' })
export const updateUser = (id, user) => request(`/users/${id}`, { method: 'PUT', body: user })