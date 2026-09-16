import { useEffect, useState } from 'react'
import { Truck, UploadSimple, ChartBar, UsersThree, SignOut } from '@phosphor-icons/react'
import './App.css'
import UploadPanel from './components/UploadPanel'
import Dashboard from './components/Dashboard'
import Reporte from './components/Reporte'
import Login from './components/Login'
import { listManifiestos, logout, me } from './api'
import type { Manifiesto, ManifiestoFilters } from './types'

type Tab = 'upload' | 'dashboard' | 'reporte'
type AuthState = 'checking' | 'out' | 'in'

export default function App() {
  const [authState, setAuthState] = useState<AuthState>('checking')
  const [username, setUsername] = useState<string | null>(null)
  const [tab, setTab] = useState<Tab>('upload')
  const [manifiestos, setManifiestos] = useState<Manifiesto[]>([])
  const [filters, setFilters] = useState<ManifiestoFilters>({})

  async function checkSession() {
    try {
      const data = await me()
      setUsername(data.username)
      setAuthState('in')
      refresh({})
    } catch {
      setAuthState('out')
    }
  }

  useEffect(() => {
    checkSession()
    const onUnauthorized = () => {
      setAuthState('out')
      setUsername(null)
    }
    window.addEventListener('auth:unauthorized', onUnauthorized)
    return () => window.removeEventListener('auth:unauthorized', onUnauthorized)
  }, [])

  async function refresh(nextFilters: ManifiestoFilters = filters) {
    const data = await listManifiestos(nextFilters)
    setManifiestos(data)
  }

  function handleFiltersChange(next: ManifiestoFilters) {
    setFilters(next)
    refresh(next)
  }

  async function handleLogout() {
    await logout()
    setAuthState('out')
    setUsername(null)
  }

  if (authState === 'checking') {
    return null
  }

  if (authState === 'out') {
    return <Login onLoggedIn={checkSession} />
  }

  return (
    <div className="app">
      <header className="app-header">
        <span className="app-header__icon">
          <Truck size={19} weight="bold" />
        </span>
        <h1>Manifiestos de Carga</h1>
        <button className="logout-button" onClick={handleLogout} aria-label="Cerrar sesión">
          <span className="logout-button__username">{username}</span>
          <SignOut size={17} />
        </button>
      </header>

      <main className="app-main">
        {tab === 'upload' && <UploadPanel onUploaded={() => refresh()} />}
        {tab === 'dashboard' && (
          <Dashboard
            manifiestos={manifiestos}
            filters={filters}
            onFiltersChange={handleFiltersChange}
            onChange={() => refresh()}
          />
        )}
        {tab === 'reporte' && <Reporte filters={filters} />}
      </main>

      <nav className="tab-bar">
        <button className={tab === 'upload' ? 'active' : ''} onClick={() => setTab('upload')}>
          <UploadSimple size={20} weight={tab === 'upload' ? 'fill' : 'regular'} />
          Subir
        </button>
        <button
          className={tab === 'dashboard' ? 'active' : ''}
          onClick={() => {
            setTab('dashboard')
            refresh()
          }}
        >
          <ChartBar size={20} weight={tab === 'dashboard' ? 'fill' : 'regular'} />
          Dashboard
        </button>
        <button className={tab === 'reporte' ? 'active' : ''} onClick={() => setTab('reporte')}>
          <UsersThree size={20} weight={tab === 'reporte' ? 'fill' : 'regular'} />
          Reporte
        </button>
      </nav>
    </div>
  )
}
