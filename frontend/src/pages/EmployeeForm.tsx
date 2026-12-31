import { zodResolver } from "@hookform/resolvers/zod";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { useNavigate, useParams } from "react-router-dom";
import { z } from "zod";
import { State } from "../components/ui";
import { useToast } from "../context/toast";
import { api } from "../lib/api";
import type { Employee, Named, Page } from "../lib/types";

const optional = z.string();
const base = z.object({
  employment_type: z.string().min(1), joining_date: z.string().min(1, "Choose a joining date"), status: optional,
  department_id: optional, designation_id: optional, manager_id: optional, work_location: z.string().max(100),
  salary: z.string().regex(/^(\d{1,10}(\.\d{1,2})?)?$/, "Enter a valid salary"),
  email: optional, full_name: optional, employee_code: optional, role: optional,
});
const creating = base.extend({
  email: z.string().email("Enter a valid email"), full_name: z.string().min(2, "Enter a name"), employee_code: z.string().min(1, "Enter an employee ID").max(30),
});
type Values = z.infer<typeof base>;
interface Options { departments: Named[]; designations: Named[]; managers: Employee[] }

function Fields({ employee, options }: { employee?: Employee; options: Options }) {
  const navigate = useNavigate();
  const client = useQueryClient();
  const toast = useToast();
  const { register, handleSubmit, formState: { errors, dirtyFields, isSubmitting } } = useForm<Values>({
    resolver: zodResolver(employee ? base : creating),
    defaultValues: {
      employment_type: employee?.employment_type ?? "full_time", joining_date: employee?.joining_date ?? "", status: employee?.status ?? "active",
      department_id: employee?.department_id ?? "", designation_id: employee?.designation_id ?? "", manager_id: employee?.manager_id ?? "",
      work_location: employee?.work_location ?? "", salary: employee?.salary ?? "", email: "", full_name: "", employee_code: "", role: "Employee",
    },
  });
  const save = handleSubmit(async (values) => {
    const entries = Object.entries(values).filter(([key]) => (employee ? key in dirtyFields : key !== "status"));
    const body = Object.fromEntries(entries.map(([key, value]) => [key, value || null]));
    try {
      const saved = await api<Employee>(employee ? `/employees/${employee.id}` : "/employees", employee ? "PATCH" : "POST", body);
      client.invalidateQueries({ queryKey: ["employees"] });
      client.invalidateQueries({ queryKey: ["employee", saved.id] });
      toast("Employee saved");
      navigate(`/employees/${saved.id}`, { replace: true });
    } catch (e) {
      toast((e as Error).message, true);
    }
  });
  const select = (name: keyof Values, label: string, items: [string, string][], blank?: string) => (
    <label>{label}
      <select className="input" {...register(name)}>
        {blank && <option value="">{blank}</option>}
        {items.map(([value, text]) => <option key={value} value={value}>{text}</option>)}
      </select>
    </label>
  );
  const input = (name: keyof Values, label: string, type = "text") => (
    <label>{label}<input type={type} className="input" {...register(name)} /><span className="text-sm text-danger">{errors[name]?.message}</span></label>
  );
  return (
    <form onSubmit={save} noValidate className="panel grid gap-3 sm:grid-cols-2">
      {!employee && <>{input("full_name", "Full name")}{input("email", "Email", "email")}{input("employee_code", "Employee ID")}{select("role", "Role", [["Employee", "Employee"], ["Manager", "Manager"]])}</>}
      {input("joining_date", "Joining date", "date")}
      {select("employment_type", "Employment type", ["full_time", "part_time", "contract", "intern"].map((v) => [v, v.replace("_", " ")]))}
      {employee && select("status", "Status", [["active", "Active"], ["probation", "Probation"], ["notice", "Notice"]])}
      {select("department_id", "Department", options.departments.map((d) => [d.id, d.name]), "Unassigned")}
      {select("designation_id", "Designation", options.designations.map((d) => [d.id, d.name]), "Unassigned")}
      {select("manager_id", "Reporting manager", options.managers.filter((m) => m.id !== employee?.id).map((m) => [m.id, m.full_name]), "None")}
      {input("work_location", "Work location")}
      {input("salary", "Salary")}
      <button className="btn sm:w-fit" disabled={isSubmitting}>Save employee</button>
    </form>
  );
}

export default function EmployeeForm() {
  const { id } = useParams();
  const query = useQuery({
    queryKey: ["employee-form", id],
    gcTime: 0,
    queryFn: async () => {
      const list = <T,>(path: string) => api<Page<T>>(`${path}?limit=100&sort_by=name&sort_order=asc`).then((p) => p.items);
      const [departments, designations, managers, employee] = await Promise.all([
        list<Named>("/departments"), list<Named>("/designations"), list<Employee>("/employees"),
        id ? api<Employee>(`/employees/${id}`) : undefined,
      ]);
      return { options: { departments, designations, managers }, employee };
    },
  });
  return (
    <>
      <h1 className="mb-4 text-2xl font-bold">{id ? "Edit employee" : "Add employee"}</h1>
      <State loading={query.isPending} error={query.error} retry={query.refetch}>
        {query.data && <Fields {...query.data} />}
      </State>
    </>
  );
}
