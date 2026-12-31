import { TaskBoard } from "../components/TaskBoard";
import { useUrlState } from "../hooks/useUrlState";

const views = { mine: ["My tasks", "mine=true"], all: ["All visible tasks", ""], overdue: ["Overdue", "overdue=true"] } as const;

export default function Tasks() {
  const { params, update } = useUrlState();
  const requested = params.get("view");
  const view = requested === "all" || requested === "overdue" ? requested : "mine";
  return (
    <>
      <h1 className="mb-4 text-2xl font-bold">Tasks</h1>
      <div className="mb-4 flex flex-wrap gap-2">
        {Object.entries(views).map(([key, [label]]) => (
          <button key={key} aria-pressed={view === key} className={view === key ? "btn" : "btn-plain"} onClick={() => update("view", key)}>{label}</button>
        ))}
      </div>
      <TaskBoard filters={views[view][1]} />
    </>
  );
}
