import { useQuery } from "@tanstack/react-query";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { Documents } from "../components/Documents";
import { State } from "../components/ui";
import { useMe } from "../context/auth";
import { api } from "../lib/api";
import type { Employee } from "../lib/types";

export default function EmployeeProfile() {
  const { id } = useParams();
  const { data: me } = useMe();
  const navigate = useNavigate();
  const { key } = useLocation();
  const query = useQuery({ queryKey: ["employee", id], queryFn: () => api<Employee>(`/employees/${id}`) });
  const e = query.data;
  const profile = useQuery({ queryKey: ["profile"], queryFn: () => api<Employee>("/employees/me"), retry: false });
  const files = me?.permission_names.includes("employees:write") || profile.data?.id === id;
  const rows = e && ([
    ["Employee ID", e.employee_code], ["Email", e.email], ["Status", e.status], ["Type", e.employment_type.replace("_", " ")],
    ["Joined", e.joining_date], ["Location", e.work_location], ["Phone", e.phone], ["Address", e.address],
    ["Emergency contact", e.emergency_contact], ["Salary", e.salary],
  ] as const).filter(([, value]) => value);
  return (
    <>
      <nav aria-label="Breadcrumb" className="mb-3 text-sm">
        {key === "default"
          ? <Link to="/employees" className="text-primary underline">Employees</Link>
          : <button className="text-primary underline" onClick={() => navigate(-1)}>Employees</button>}
        <span className="text-muted"> / {e?.full_name}</span>
      </nav>
      <State loading={query.isPending} error={query.error} retry={query.refetch}>
        <h1 className="mb-4 text-2xl font-bold">{e?.full_name}</h1>
        {me?.permission_names.includes("employees:write") && <Link to={`/employees/${id}/edit`} className="btn-plain mb-4">Edit employee</Link>}
        <dl className="panel grid gap-4 sm:grid-cols-2">
          {rows?.map(([label, value]) => (
            <div key={label}><dt className="text-sm text-muted">{label}</dt><dd className="break-words">{value}</dd></div>
          ))}
        </dl>
        {files && <section className="panel mt-4"><h2 className="mb-2 font-bold">Documents</h2><Documents owner="employee" ownerId={id!} /></section>}
      </State>
    </>
  );
}
