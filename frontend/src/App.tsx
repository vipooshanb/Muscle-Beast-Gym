import { lazy, Suspense, useEffect, type ReactNode } from 'react'
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { AppProvider, portalOf, useApp } from './context/AppContext'
import Website from './features/website/Website'
import type { Role } from './types/api'

const Login = lazy(() => import('./features/account/Login'))
const Register = lazy(() => import('./features/account/Register'))
const StaffPortal = lazy(() => import('./features/staff/StaffPortal'))
const MemberPortal = lazy(() => import('./features/member/MemberPortal'))

/** Each portal opens for one kind of person. Others go to their own portal, visitors to the login page. */
function Only({ role, children }: { role: Role; children: ReactNode }) {
  const { me } = useApp()
  if (!me) return <Navigate to="/login" replace />
  return me.role === role ? children : <Navigate to={portalOf(me)} replace />
}

function TopOfPage() {
  const { pathname } = useLocation()
  useEffect(() => { window.scrollTo(0, 0) }, [pathname])
  return null
}

export default function App() {
  return (
    <BrowserRouter>
      <AppProvider>
        <TopOfPage />
        <Suspense fallback={null}>
          <Routes>
            <Route path="/" element={<Website />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/admin/*" element={<Only role="owner"><StaffPortal /></Only>} />
            <Route path="/reception/*" element={<Only role="reception"><StaffPortal /></Only>} />
            <Route path="/member/*" element={<Only role="member"><MemberPortal /></Only>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Suspense>
      </AppProvider>
    </BrowserRouter>
  )
}
