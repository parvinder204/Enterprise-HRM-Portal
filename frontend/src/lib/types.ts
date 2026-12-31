export interface Me { id: string; full_name: string; email: string; role_names: string[]; permission_names: string[] }
export interface Page<T> { items: T[]; pagination: { page: number; total_pages: number; total_items: number; has_next: boolean; has_previous: boolean } }
export interface Employee {
  id: string; employee_code: string; full_name: string; email: string; department_id: string | null;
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
