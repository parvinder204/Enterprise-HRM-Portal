import { FormEvent, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { api } from "../lib/api";

export default function Password() {
  const token = useLocation().hash.slice(1);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const value = String(new FormData(event.currentTarget).get("value"));
    setBusy(true);
    try {
      if (token) await api("/auth/reset-password", "POST", { token, password: value });
      else await api("/auth/forgot-password", "POST", { email: value });
      setMessage(token ? "Password saved. You can sign in now." : "If the account exists, an email is on its way.");
    } catch (e) {
      setMessage((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <main className="grid min-h-screen place-items-center bg-sidebar p-4">
      <form onSubmit={submit} className="panel w-full max-w-sm space-y-4 p-6">
        <h1 className="text-2xl font-bold">{token ? "Set your password" : "Reset your password"}</h1>
        <label className="block">{token ? "New password" : "Email"}
          <input name="value" required className="input mt-1" type={token ? "password" : "email"} minLength={token ? 12 : undefined} autoComplete={token ? "new-password" : "username"} />
        </label>
        {token && <p className="text-sm text-muted">Use 12 or more characters with upper and lower case, a digit and a symbol.</p>}
        {message && <p role="status">{message}</p>}
        <button className="btn w-full" disabled={busy}>{token ? "Save password" : "Email me a link"}</button>
        <Link to="/login" className="block text-primary underline">Back to sign in</Link>
      </form>
    </main>
  );
}
