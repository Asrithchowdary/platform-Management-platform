import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { FullPageLoader } from './Spinner'

export function ProtectedRoute() {
  const { token, loading } = useAuth()

  if (loading) {
    return <FullPageLoader />
  }
  if (!token) {
    return <Navigate to="/login" replace />
  }
  return <Outlet />
}
