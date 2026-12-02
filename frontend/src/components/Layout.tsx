import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Avatar } from './Avatar'

export function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <NavLink to="/" className="brand" aria-label="Planner home">
            <span className="brand-mark" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <rect x="3.5" y="4.5" width="17" height="15" rx="3" />
                <path d="M8 9.5h8M8 13h5" strokeLinecap="round" />
              </svg>
            </span>
            <span>
              Planner<span className="brand-accent">.</span>
            </span>
          </NavLink>

          <nav className="main-nav" aria-label="Main navigation">
            <NavLink to="/" end className={({ isActive }) => (isActive ? 'nav-link active' : 'nav-link')}>
              Dashboard
            </NavLink>
            <NavLink
              to="/projects"
              className={({ isActive }) => (isActive ? 'nav-link active' : 'nav-link')}
            >
              Projects
            </NavLink>
          </nav>

          <div className="user-menu">
            {user ? (
              <>
                <Avatar name={user.username} size="sm" />
                <span className="user-name">{user.username}</span>
              </>
            ) : null}
            <button type="button" className="btn btn-ghost btn-sm" onClick={handleLogout}>
              Log out
            </button>
          </div>
        </div>
      </header>

      <main className="page">
        <Outlet />
      </main>

      <footer className="footer">
        <span>Planner · Project Management Platform</span>
      </footer>
    </div>
  )
}
