import { useState } from "react";

export function ConfirmButton({ label, onConfirm }: { label: string; onConfirm: () => void }) {
  const [armed, setArmed] = useState(false);
  return (
    <button className={`btn-plain ${armed ? "text-danger" : ""}`} onBlur={() => setArmed(false)}
      onClick={() => { if (armed) onConfirm(); setArmed(!armed); }}>
      {armed ? `Confirm: ${label.toLowerCase()}` : label}
    </button>
  );
}
