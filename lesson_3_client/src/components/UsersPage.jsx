import { useEffect, useState } from 'react'
import { getUsers, updateUser, deleteUser } from '../api'

export default function UsersPage({ currentUser }) {
  const [users, setUsers] = useState([])
  const [roleFilter, setRoleFilter] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    loadUsers()
  }, [roleFilter])

  async function loadUsers() {
    try {
      setError('')
      const params = roleFilter ? { role: roleFilter } : {}
      const data = await getUsers(params)
      setUsers(data)
    } catch (e) {
      setError(e.message)
    }
  }

  async function handleRoleChange(userId, newRole) {
    try {
      setError('')
      const updated = await updateUser(userId, { role: newRole })
      setUsers(users.map((u) => (u.id === updated.id ? updated : u)))
    } catch (e) {
      setError(e.message)
    }
  }

  async function handleToggleActive(user) {
    try {
      setError('')
      const updated = await updateUser(user.id, { is_active: !user.is_active })
      setUsers(users.map((u) => (u.id === updated.id ? updated : u)))
    } catch (e) {
      setError(e.message)
    }
  }

  async function handleDelete(userId) {
    if (!confirm('למחוק משתמש זה לצמיתות?')) return
    try {
      setError('')
      await deleteUser(userId)
      setUsers(users.filter((u) => u.id !== userId))
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <section className="panel">
      <h2>ניהול משתמשים</h2>
      {error && <p className="error">{error}</p>}

      <div className="row-actions" style={{ marginBottom: '16px' }}>
        <label>סינון לפי תפקיד: </label>
        <select value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)}>
          <option value="">הכל</option>
          <option value="admin">מנהל (admin)</option>
          <option value="secretary">מזכיר (secretary)</option>
          <option value="user">משתמש (user)</option>
        </select>
      </div>

      <table className="users-table">
        <thead>
          <tr>
            <th>ID</th>
            <th>שם</th>
            <th>שם משתמש</th>
            <th>אימייל</th>
            <th>תפקיד</th>
            <th>סטטוס</th>
            <th>פעולות</th>
          </tr>
        </thead>
        <tbody>
          {users.map((u) => (
            <tr key={u.id}>
              <td>{u.id}</td>
              <td>{u.name}</td>
              <td>{u.user_name}</td>
              <td>{u.email}</td>
              <td>
                {currentUser.role === 'admin' ? (
                  <select value={u.role} onChange={(e) => handleRoleChange(u.id, e.target.value)}>
                    <option value="user">user</option>
                    <option value="secretary">secretary</option>
                    <option value="admin">admin</option>
                  </select>
                ) : (
                  u.role
                )}
              </td>
              <td>
                <button
                  className={u.is_active ? 'secondary' : 'danger'}
                  onClick={() => handleToggleActive(u)}
                >
                  {u.is_active ? 'פעיל' : 'חסום'}
                </button>
              </td>
              <td>
                {(currentUser.role === 'admin' || currentUser.id === u.id) && (
                  <button className="danger" onClick={() => handleDelete(u.id)}>
                    מחק
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}