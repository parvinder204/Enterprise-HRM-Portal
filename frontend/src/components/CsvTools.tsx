import { useQueryClient } from "@tanstack/react-query";
import { ChangeEvent, useState } from "react";
import { useToast } from "../context/toast";
import { api } from "../lib/api";

export function CsvTools() {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const client = useQueryClient();
  const toast = useToast();
  const exportCsv = async () => {
    try {
      await api("/auth/me");
      location.assign("/api/v1/employees/export.csv");
    } catch (e) {
      toast((e as Error).message, true);
    }
  };
  const importCsv = async (event: ChangeEvent<HTMLInputElement>) => {
    const input = event.target;
    const file = input.files?.[0];
    if (!file) return;
    const body = new FormData();
    body.set("file", file);
    setBusy(true);
    setMessage("");
    try {
      const { imported } = await api<{ imported: number }>("/employees/import", "POST", body);
      client.invalidateQueries({ queryKey: ["employees"] });
      toast(`${imported} employees imported`);
    } catch (e) {
      setMessage((e as Error).message);
    } finally {
      setBusy(false);
      input.value = "";
    }
  };
  return (
    <div className="panel mb-4 space-y-2">
      <div className="flex flex-wrap items-center gap-3">
        <button className="btn-plain" onClick={exportCsv}>Export CSV</button>
        <label className="text-sm">{busy ? "Importing" : "Import CSV"}
          <input type="file" accept=".csv" disabled={busy} onChange={importCsv} className="ml-2 max-w-full" />
        </label>
      </div>
      <p className="text-sm text-muted">Use the exported file’s columns. Up to 500 new employees; if any row fails, none are imported.</p>
      {message && <p role="alert" className="break-words text-danger">{message}</p>}
    </div>
  );
}
