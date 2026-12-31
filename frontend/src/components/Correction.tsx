import { FormEvent, useState } from "react";
import { useAction } from "../hooks/useAction";

export function Correction({ id }: { id: string }) {
  const [open, setOpen] = useState(false);
  const action = useAction(["attendance"], () => setOpen(false));
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const at = (key: string) => new Date(String(data.get(key))).toISOString();
    action.mutate({ path: `/attendance/${id}`, method: "PATCH", body: { check_in: at("check_in"), check_out: at("check_out"), reason: data.get("reason") }, done: "Attendance corrected" });
  };
  return (
    <div className="md:col-span-4">
      <button className="text-sm text-primary underline" aria-expanded={open} onClick={() => setOpen(!open)}>Correct</button>
      {open && (
        <form onSubmit={submit} className="mt-2 grid gap-2 sm:grid-cols-4">
          <input name="check_in" type="datetime-local" required className="input" aria-label="Check in" />
          <input name="check_out" type="datetime-local" required className="input" aria-label="Check out" />
          <input name="reason" required minLength={5} maxLength={300} className="input" placeholder="Reason" aria-label="Reason" />
          <button className="btn">Save</button>
        </form>
      )}
    </div>
  );
}
