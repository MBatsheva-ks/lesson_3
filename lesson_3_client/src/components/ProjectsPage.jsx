import { useEffect, useState } from 'react'
import {
  getProjects,
  createProject,
  updateProject,
  deleteProject,
  getTasks,
  createTask,
  updateTask,
  deleteTask,
} from '../api'

export default function ProjectsPage({ currentUser }) {
  const [projects, setProjects] = useState([])
  const [selectedProject, setSelectedProject] = useState(null)
  const [tasks, setTasks] = useState([])
  const [error, setError] = useState('')

  // טופס פרויקט חדש / עריכה
  const [projectForm, setProjectForm] = useState({ name: '', description: '', owner_id: '' })
  const [editingProjectId, setEditingProjectId] = useState(null)

  // טופס משימה חדשה
  const [taskForm, setTaskForm] = useState({
    title: '',
    description: '',
    status: 'todo',
    priority: 'medium',
    user_id: '',
  })

  useEffect(() => {
    loadProjects()
  }, [])

  useEffect(() => {
    if (selectedProject) {
      loadTasks(selectedProject.id)
    } else {
      setTasks([])
    }
  }, [selectedProject])

  async function loadProjects() {
    try {
      setError('')
      const data = await getProjects()
      setProjects(data)
    } catch (e) {
      setError(e.message)
    }
  }

  async function loadTasks(projectId) {
    try {
      setError('')
      const data = await getTasks({ project_id: projectId })
      setTasks(data)
    } catch (e) {
      setError(e.message)
    }
  }

  // ---------- פעולות פרויקטים ----------
  async function handleProjectSubmit(e) {
    e.preventDefault()
    setError('')
    try {
      const payload = {
        name: projectForm.name,
        description: projectForm.description || null,
      }
      if (currentUser.role === 'admin' && projectForm.owner_id) {
        payload.owner_id = Number(projectForm.owner_id)
      }

      if (editingProjectId) {
        const updated = await updateProject(editingProjectId, payload)
        setProjects(projects.map((p) => (p.id === updated.id ? updated : p)))
        if (selectedProject?.id === updated.id) setSelectedProject(updated)
        setEditingProjectId(null)
      } else {
        const created = await createProject(payload)
        setProjects([...projects, created])
      }
      setProjectForm({ name: '', description: '', owner_id: '' })
    } catch (e) {
      setError(e.message)
    }
  }

  function startEditProject(project) {
    setEditingProjectId(project.id)
    setProjectForm({
      name: project.name,
      description: project.description || '',
      owner_id: project.owner_id || '',
    })
  }

  async function handleDeleteProject(id) {
    if (!confirm('למחוק את הפרויקט?')) return
    try {
      await deleteProject(id)
      setProjects(projects.filter((p) => p.id !== id))
      if (selectedProject?.id === id) setSelectedProject(null)
    } catch (e) {
      setError(e.message)
    }
  }

  // ---------- פעולות משימות ----------
  async function handleTaskSubmit(e) {
    e.preventDefault()
    if (!selectedProject) return
    setError('')
    try {
      const payload = {
        title: taskForm.title,
        description: taskForm.description || null,
        status: taskForm.status,
        priority: taskForm.priority,
        project_id: selectedProject.id,
      }
      if (currentUser.role === 'admin' && taskForm.user_id) {
        payload.user_id = Number(taskForm.user_id)
      }

      const created = await createTask(payload)
      setTasks([...tasks, created])
      setTaskForm({ title: '', description: '', status: 'todo', priority: 'medium', user_id: '' })
    } catch (e) {
      setError(e.message)
    }
  }

  async function handleTaskStatusChange(taskId, newStatus) {
    try {
      const updated = await updateTask(taskId, { status: newStatus })
      setTasks(tasks.map((t) => (t.id === updated.id ? updated : t)))
    } catch (e) {
      setError(e.message)
    }
  }

  async function handleTaskPriorityChange(taskId, newPriority) {
    try {
      const updated = await updateTask(taskId, { priority: newPriority })
      setTasks(tasks.map((t) => (t.id === updated.id ? updated : t)))
    } catch (e) {
      setError(e.message)
    }
  }

  async function handleDeleteTask(taskId) {
    try {
      await deleteTask(taskId)
      setTasks(tasks.filter((t) => t.id !== taskId))
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <div className="dashboard">
      {error && <p className="error">{error}</p>}

      <div className="split-view">
        {/* עמודת פרויקטים */}
        <section className="panel">
          <h2>פרויקטים</h2>
          <form onSubmit={handleProjectSubmit} className="inline-form">
            <input
              placeholder="שם פרויקט"
              value={projectForm.name}
              onChange={(e) => setProjectForm({ ...projectForm, name: e.target.value })}
              required
            />
            <input
              placeholder="תיאור (אופציונלי)"
              value={projectForm.description}
              onChange={(e) => setProjectForm({ ...projectForm, description: e.target.value })}
            />
            {currentUser.role === 'admin' && !editingProjectId && (
              <input
                type="number"
                placeholder="מזהה בעלים (owner_id - אופציונלי)"
                value={projectForm.owner_id}
                onChange={(e) => setProjectForm({ ...projectForm, owner_id: e.target.value })}
              />
            )}
            <div className="row-actions">
              <button type="submit">{editingProjectId ? 'שמור עדכון' : 'הוסף פרויקט'}</button>
              {editingProjectId && (
                <button
                  type="button"
                  className="secondary"
                  onClick={() => {
                    setEditingProjectId(null)
                    setProjectForm({ name: '', description: '', owner_id: '' })
                  }}
                >
                  ביטול
                </button>
              )}
            </div>
          </form>

          <ul className="item-list">
            {projects.map((p) => (
              <li
                key={p.id}
                className={`card ${selectedProject?.id === p.id ? 'selected' : ''}`}
                onClick={() => setSelectedProject(p)}
              >
                <div className="card-header">
                  <strong>{p.name}</strong>
                  <small>בעלים #{p.owner_id}</small>
                </div>
                {p.description && <p className="desc">{p.description}</p>}
                <div className="row-actions" onClick={(e) => e.stopPropagation()}>
                  <button className="secondary" onClick={() => startEditProject(p)}>
                    ערוך
                  </button>
                  <button className="danger" onClick={() => handleDeleteProject(p.id)}>
                    מחק
                  </button>
                </div>
              </li>
            ))}
            {projects.length === 0 && <p>אין פרויקטים להצגה.</p>}
          </ul>
        </section>

        {/* עמודת משימות של הפרויקט הנבחר */}
        <section className="panel">
          <h2>{selectedProject ? `משימות בפרויקט: ${selectedProject.name}` : 'בחר פרויקט לצפייה במשימות'}</h2>

          {selectedProject && (
            <>
              <form onSubmit={handleTaskSubmit} className="inline-form">
                <input
                  placeholder="כותרת משימה"
                  value={taskForm.title}
                  onChange={(e) => setTaskForm({ ...taskForm, title: e.target.value })}
                  required
                />
                <input
                  placeholder="תיאור משימה"
                  value={taskForm.description}
                  onChange={(e) => setTaskForm({ ...taskForm, description: e.target.value })}
                />
                <div className="row-actions">
                  <select
                    value={taskForm.status}
                    onChange={(e) => setTaskForm({ ...taskForm, status: e.target.value })}
                  >
                    <option value="todo">לביצוע (To Do)</option>
                    <option value="in_progress">בתהליך (In Progress)</option>
                    <option value="done">הושלם (Done)</option>
                  </select>
                  <select
                    value={taskForm.priority}
                    onChange={(e) => setTaskForm({ ...taskForm, priority: e.target.value })}
                  >
                    <option value="low">עדיפות נמוכה</option>
                    <option value="medium">עדיפות בינונית</option>
                    <option value="high">עדיפות גבוהה</option>
                  </select>
                </div>
                {currentUser.role === 'admin' && (
                  <input
                    type="number"
                    placeholder="מזהה משתמש מבצע (user_id - אופציונלי)"
                    value={taskForm.user_id}
                    onChange={(e) => setTaskForm({ ...taskForm, user_id: e.target.value })}
                  />
                )}
                <button type="submit">הוסף משימה</button>
              </form>

              <ul className="item-list">
                {tasks.map((t) => (
                  <li key={t.id} className="card">
                    <div className="card-header">
                      <strong>{t.title}</strong>
                      <small>משתמש #{t.user_id}</small>
                    </div>
                    {t.description && <p className="desc">{t.description}</p>}
                    <div className="row-actions">
                      <select
                        value={t.status}
                        onChange={(e) => handleTaskStatusChange(t.id, e.target.value)}
                      >
                        <option value="todo">לביצוע</option>
                        <option value="in_progress">בתהליך</option>
                        <option value="done">הושלם</option>
                      </select>

                      <select
                        value={t.priority}
                        onChange={(e) => handleTaskPriorityChange(t.id, e.target.value)}
                      >
                        <option value="low">נמוכה</option>
                        <option value="medium">בינונית</option>
                        <option value="high">גבוהה</option>
                      </select>

                      <button className="danger" onClick={() => handleDeleteTask(t.id)}>
                        מחק
                      </button>
                    </div>
                  </li>
                ))}
                {tasks.length === 0 && <p>אין משימות בפרויקט זה.</p>}
              </ul>
            </>
          )}
        </section>
      </div>
    </div>
  )
}