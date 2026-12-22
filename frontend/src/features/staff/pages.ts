import {
  Activity, BarChart3, Briefcase, CalendarCheck, CreditCard, Layers, LayoutGrid, QrCode, Settings, Ticket, Users, Utensils, Wallet, type LucideIcon,
} from 'lucide-react'

export interface PageInfo { to: string; label: string; icon: LucideIcon; needs?: string[]; owner?: boolean }

// One list for the menu, the search box and the routes. "needs" are the switches in Settings.
export const workspace: PageInfo[] = [
  { to: '', label: 'Overview', icon: LayoutGrid },
  { to: 'members', label: 'Members', icon: Users, needs: ['members'] },
  { to: 'plans', label: 'Membership Plans', icon: Layers, needs: ['plans'] },
  { to: 'payments', label: 'Payments', icon: CreditCard, needs: ['payments', 'approvals'] },
  { to: 'attendance', label: 'Attendance', icon: CalendarCheck, needs: ['attendance'] },
  { to: 'access', label: 'QR Access', icon: QrCode, needs: ['door'] },
  { to: 'workouts', label: 'Workout Plans', icon: Activity, needs: ['workouts'] },
  { to: 'meals', label: 'Meal Plans', icon: Utensils, needs: ['meals'] },
  { to: 'tickets', label: 'Tickets', icon: Ticket, needs: ['tickets'] },
]
export const business: PageInfo[] = [
  { to: 'reports', label: 'Reports & Analytics', icon: BarChart3, needs: ['reports'] },
  { to: 'expenses', label: 'Expenses', icon: Wallet, needs: ['expenses'] },
  { to: 'staff', label: 'Staff Management', icon: Briefcase, owner: true },
  { to: 'settings', label: 'Settings', icon: Settings, owner: true },
]
