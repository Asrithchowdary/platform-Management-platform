import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

interface AuthShellProps {
  title: string
  subtitle: string
  children: ReactNode
  footer: ReactNode
}

export function AuthShell({ title, subtitle, children, footer }: AuthShellProps) {
  return (
    <div className="auth-shell">
      <aside className="auth-aside">
        <Link to="/" className="brand brand-light">
          <span className="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <rect x="3.5" y="4.5" width="17" height="15" rx="3" />
              <path d="M8 9.5h8M8 13h5" strokeLinecap="round" />
            </svg>
          </span>
          <span>
            Planner<span className="brand-accent">.</span>
          </span>
        </Link>
        <h1>
          Plan the work.
          <br />
          Ship it together.
        </h1>
        <p className="auth-aside-text">
          Projects, tasks and team members in one focused workspace. Access is governed by a
          centralized policy engine, not scattered role checks.
        </p>
        <ul className="auth-points">
          <li>Member-scoped project visibility</li>
          <li>Creator and assignee task ownership</li>
          <li>Search, filters and pagination built in</li>
        </ul>
      </aside>

      <main className="auth-main">
        <div className="auth-card">
          <div className="auth-card-heading">
            <h2>{title}</h2>
            <p className="muted">{subtitle}</p>
          </div>
          {children}
          <div className="auth-footer">{footer}</div>
        </div>
      </main>
    </div>
  )
}
