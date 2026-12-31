import { useSearchParams } from "react-router-dom";
import { AuditPanel } from "../components/AuditPanel";
import { OrgPanel } from "../components/OrgPanel";
import { UsersPanel } from "../components/UsersPanel";
import { useMe } from "../context/auth";

const tabs = [
  { key: "departments", label: "Departments", needs: "departments:write" },
  { key: "designations", label: "Designations", needs: "departments:write" },
  { key: "users", label: "Users", needs: "users:manage" },
  { key: "audit", label: "Audit log", needs: "audit:read" },
];

export default function Admin() {
  const { data: me } = useMe();
  const [params, setParams] = useSearchParams();
  const allowed = tabs.filter((t) => me?.permission_names.includes(t.needs));
  const tab = allowed.find((t) => t.key === params.get("tab")) ?? allowed[0];
  if (!tab) return <p className="panel">You don’t have access to administration.</p>;
  return (
    <>
      <h1 className="mb-4 text-2xl font-bold">Administration</h1>
      <div className="mb-4 flex flex-wrap gap-2">
        {allowed.map((t) => (
          <button key={t.key} aria-pressed={t === tab} className={t === tab ? "btn" : "btn-plain"} onClick={() => setParams({ tab: t.key })}>{t.label}</button>
        ))}
      </div>
      {tab.key === "users" ? <UsersPanel /> : tab.key === "audit" ? <AuditPanel /> : <OrgPanel key={tab.key} kind={tab.key as "departments" | "designations"} />}
    </>
  );
}
