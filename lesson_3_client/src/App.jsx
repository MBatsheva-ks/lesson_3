import { useEffect, useState } from 'react'
import { getMe, getToken, login, logout, register } from './api'
import './App.css'
import ProjectsPage from './components/ProjectsPage'
import UsersPage from './components/UsersPage'

function App() {
  const [user, setUser] = useState(null)
  const [checking, setChecking] = useState(Boolean(getToken()))
  const [activeTab, setActiveTab] = useState('projects')

  useEffect(() => {
    if (!getToken()) return
    getMe()
      .then(setUser)
      .catch(() => logout())
      .finally(() => setChecking(false))
  }, [])

  if (checking) return <main className="app">טוען...</main>

  if (!user) return <AuthForm onLogin={setUser} />

  const canManageUsers = user.role === 'admin' || user.role === 'secretary'

  return (
    <main className="app wide">
      <header className="top-bar">
        <div>
          <h1>שלום, {user.name}</h1>
          <p>
            מחובר/ת כ-<b>{user.user_name}</b> (תפקיד: {user.role})
          </p>
        </div>

        <nav className="nav-tabs">
          <button
            className={activeTab === 'projects' ? '' : 'secondary'}
            onClick={() => setActiveTab('projects')}
          >
            פרויקטים ומשימות
          </button>
          {canManageUsers && (
            <button
              className={activeTab === 'users' ? '' : 'secondary'}
              onClick={() => setActiveTab('users')}
            >
              ניהול משתמשים
            </button>
          )}
          <button
            className="danger"
            onClick={() => {
              logout()
              setUser(null)
            }}
          >
            התנתקות
          </button>
        </nav>
      </header>

      {activeTab === 'projects' && <ProjectsPage currentUser={user} />}
      {activeTab === 'users' && canManageUsers && <UsersPage currentUser={user} />}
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