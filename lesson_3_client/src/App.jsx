import { useEffect, useState } from 'react'
import { getMe, getToken, login, logout, register } from './api'
import './App.css'
import ProjectsPage from './components/ProjectsPage'

function App() {
  const [user, setUser] = useState(null)
  const [checking, setChecking] = useState(Boolean(getToken()))

  // אם נשמר טוקן מהתחברות קודמת – בודקים מול השרת מי המשתמש
  useEffect(() => {
    if (!getToken()) return
    getMe()
      .then(setUser)
      .catch(() => logout())
      .finally(() => setChecking(false))
  }, [])

  if (checking) return <main className="app">טוען...</main>

  if (!user) return <AuthForm onLogin={setUser} />

  return (
    <main className="app">
      <h1>שלום, {user.name}</h1>
      <p>
        מחובר/ת כ-<b>{user.user_name}</b> (תפקיד: {user.role})
      </p>
      <button
        onClick={() => {
          logout()
          setUser(null)
        }}
        
      >
        התנתקות
      </button >
      <ProjectsPage /> 
    </main>
  )
}

function AuthForm({ onLogin }) {
  const [mode, setMode] = useState('login')
  const [form, setForm] = useState({ name: '', email: '', user_name: '', password: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value })

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      if (mode === 'register') await register(form)
      await login(form.user_name, form.password)
      onLogin(await getMe())
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="app">
      <h1>{mode === 'login' ? 'התחברות' : 'הרשמה'}</h1>
      <form onSubmit={handleSubmit}>
        {mode === 'register' && (
          <>
            <input placeholder="שם מלא" value={form.name} onChange={update('name')} required />
            <input type="email" placeholder="אימייל" value={form.email} onChange={update('email')} required />
          </>
        )}
        <input placeholder="שם משתמש" value={form.user_name} onChange={update('user_name')} required />
        <input type="password" placeholder="סיסמה" value={form.password} onChange={update('password')} required />
        <button type="submit" disabled={loading}>
          {loading ? 'שולח...' : mode === 'login' ? 'התחבר' : 'הירשם'}
        </button>
      </form>
      {error && <p className="error">{error}</p>}
      <button className="link" onClick={() => setMode(mode === 'login' ? 'register' : 'login')}>
        {mode === 'login' ? 'אין לך חשבון? להרשמה' : 'יש לך חשבון? להתחברות'}
      </button>
    </main>
  )
}

export default App
