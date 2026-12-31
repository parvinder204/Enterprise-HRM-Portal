export interface Me { id: string; full_name: string; email: string; role_names: string[]; permission_names: string[] }
export interface Page<T> { items: T[]; pagination: { page: number; total_pages: number; total_items: number; has_next: boolean; has_previous: boolean } }
export interface Employee {
  id: string; employee_code: string; full_name: string; email: string; department_id: string | null; designation_id: string | null; manager_id: string | null;
  employment_type: string; status: string; joining_date: string; work_location: string | null;
  phone?: string | null; address?: string | null; emergency_contact?: string | null; salary?: string | null;
}
export interface Named { id: string; name: string }
export interface Attendance {
  id: string; employee_name: string; work_date: string; check_in: string; check_out: string | null;
  is_late: boolean; left_early: boolean; worked_minutes: number;
}
export interface Leave {
  id: string; employee_id: string; employee_name: string; leave_type_name: string;
  start_date: string; end_date: string; days: number; reason: string; status: string;
}
export interface Project {
  id: string; name: string; description: string; start_date: string; end_date: string; status: string; priority: string;
  manager_id: string; member_ids: string[]; member_names: string[]; progress?: number; budget?: string | null;
}
export interface Task {
  id: string; title: string; status: string; priority: string; due_date: string | null;
  assignee_ids: string[]; assignee_names: string[];
}
export interface Conversation {
  id: string; title: string | null; unread: number;
  members: { user_id: string; full_name: string; last_read_at: string | null; last_delivered_at: string | null }[];
}
export interface Message { id: string; sender_id: string; body: string; created_at: string }
export interface Cycle { id: string; name: string; is_open: boolean; rating_max: number }
