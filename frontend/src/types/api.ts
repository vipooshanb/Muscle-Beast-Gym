// The shapes the backend sends. They match backend/app/schemas.

export type Status = 'active' | 'expiring' | 'expired' | 'pending' | 'blocked' | 'rejected'
export interface Plan { id: number; name: string; months: number; price: number; people: number; note: string }
export interface StaffPlan extends Plan { active: boolean; public: boolean; members: number }
export interface Branch { id: number; name: string; address: string }
export interface Site { name: string; phone: string; email: string; branches: Branch[]; plans: Plan[] }
export type Role = 'owner' | 'reception' | 'member'
export interface Me { role: Role; name: string; features: string[]; branches: Branch[]; fixed_branch: number | null }
export interface Member {
  id: number; name: string; phone: string; status: Status; plan: string; plan_id: number; months: number; price: number
  branch: string; branch_id: number; payer_id: number | null; expires_on: string | null; finger_no: number | null; created_at: string
}
export interface Payment {
  id: number; receipt_no: number; invoice_no: number; member_id: number; member: string; plan: string; months: number; amount: number
  method: 'cash' | 'card' | 'bank'; period_start: string | null; period_end: string | null; taken_by: string; paid_at: string
  cancelled_by: string | null; cancel_reason: string | null
}
export interface DoorEvent {
  id: number; member_id: number | null; staff: boolean; direction: 'in' | 'out'; name: string | null; plan: string | null; expires_on: string | null
  branch: string; method: 'qr' | 'finger' | 'desk'; granted: boolean; reason: string; at: string
}
export interface Invoice {
  id: number; number: number; member_id: number; member: string; phone: string; joined: string; plan_id: number; plan: string; months: number
  amount: number; paid: number; left: number; due_on: string; period_start: string | null; period_end: string | null
  status: 'due' | 'part' | 'overdue' | 'paid' | 'cancelled'; days_late: number; note: string; created_at: string
}
export interface PersonRef { id: number; name: string }
export interface MemberDetail extends Member {
  payments: Payment[]; visits: DoorEvent[]; bill: Invoice | null; payer: PersonRef | null; group: PersonRef[]; group_size: number
  programs: { assignment_id: number; program_id: number; kind: ProgramKind; name: string; active_days: number }[]
}
export type Answer = 'waiting' | 'approved' | 'rejected'
export interface Renewal {
  id: number; member_id: number; member: string; plan: string; months: number; price: number; now_plan: string; expires_on: string | null
  status: Answer; reason: string; decided_by: string | null; created_at: string
}
export interface Slip {
  id: number; member_id: number; member: string; invoice_no: number; plan: string; left: number; amount: number; note: string
  status: Answer; reason: string; decided_by: string | null; created_at: string
}
export interface Todo { registrations: number; renewals: number; slips: number; tickets: number }
export type ProgramKind = 'workout' | 'meal'
export interface Item { id?: string; name: string; sets?: number | null; reps?: string; rest?: number | null; meal?: string; kcal?: number | null }
export interface ProgramDay { name: string; items: Item[] }
export interface ReadyProgram { kind: ProgramKind; name: string; note: string; days: ProgramDay[] }
export interface Program extends ReadyProgram { id: number; followers: number }
export interface Ticket {
  id: number; member_id: number | null; subject: string; category: string; status: 'open' | 'closed'; answered: boolean
  created_by: string; created_at: string; updated_at: string
}
export interface TicketDetail extends Ticket { messages: { id: number; author: string; from_staff: boolean; text: string; at: string }[] }
export interface Page<T> { total: number; items: T[] }
