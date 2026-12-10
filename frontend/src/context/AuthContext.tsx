import { createContext, useContext, useState, useEffect, ReactNode } from 'react'
import api from '../services/api'

interface AuthState {
  token: string | null
  username: string | null
  isAuthenticated: boolean
}

interface AuthContextValue extends AuthState {
  login: (username: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [auth, setAuth] = useState<AuthState>(() => {
    const token = localStorage.getItem('tcs_token')
    const username = localStorage.getItem('tcs_username')
    return { token, username, isAuthenticated: !!token }
  })

  useEffect(() => {
    if (auth.token) {
      api.defaults.headers.common['Authorization'] = `Bearer ${auth.token}`
    } else {
      delete api.defaults.headers.common['Authorization']
    }
  }, [auth.token])

  const login = async (username: string, password: string) => {
    const form = new URLSearchParams()
    form.append('username', username)
    form.append('password', password)
    const res = await api.post('/api/auth/login', form, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
    const { access_token, username: user } = res.data
    localStorage.setItem('tcs_token', access_token)
    localStorage.setItem('tcs_username', user)
    api.defaults.headers.common['Authorization'] = `Bearer ${access_token}`
    setAuth({ token: access_token, username: user, isAuthenticated: true })
  }

  const logout = () => {
    localStorage.removeItem('tcs_token')
    localStorage.removeItem('tcs_username')
    delete api.defaults.headers.common['Authorization']
    setAuth({ token: null, username: null, isAuthenticated: false })
  }

  return (
    <AuthContext.Provider value={{ ...auth, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
