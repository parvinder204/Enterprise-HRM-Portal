export interface Me { id: string; full_name: string; email: string; role_names: string[]; permission_names: string[] }
export interface Page<T> { items: T[]; pagination: { page: number; total_pages: number; total_items: number; has_next: boolean; has_previous: boolean } }
export interface Employee {
  id: string; employee_code: string; full_name: string; email: string; department_id: string | null;
  employment_type: string; status: string; joining_date: string; work_location: string | null;
  phone?: string | null; address?: string | null; emergency_contact?: string | null; salary?: string | null;
}
export interface Named { id: string; name: string }
