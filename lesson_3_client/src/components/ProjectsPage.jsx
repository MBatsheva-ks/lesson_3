import { useEffect, useState } from 'react'
import { getProjects } from '../api'

export default function ProjectsPage() {
  const [projects, setProjects] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    // לטעון את הפרויקטים מהשרת ולשמור אותם ב-projects
    getProjects().then(setProjects).catch((e) => setError(e.message))
  }, [])

  return (
    <section>
      <h2>פרויקטים</h2>
      {error && <p className="error">{error}</p>}
      <ul>
        {/* להציג כל פרויקט כ-<li> עם השם שלו */}
        {projects.map((p) => <li key={p.id}>{p.name}</li>)}
      </ul>
    </section>
  )
}