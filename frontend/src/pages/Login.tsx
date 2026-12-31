import { zodResolver } from "@hookform/resolvers/zod";
import { useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { z } from "zod";
import { api } from "../lib/api";
import type { Me } from "../lib/types";

const schema = z.object({ email: z.string().email("Enter a valid email"), password: z.string().min(1, "Enter your password") });
type Values = z.infer<typeof schema>;

export default function Login() {
  const { register, handleSubmit, setError, formState: { errors, isSubmitting } } = useForm<Values>({ resolver: zodResolver(schema) });
  const client = useQueryClient();
  const navigate = useNavigate();
  const from = useLocation().state?.from ?? "/";
  const submit = handleSubmit(async (values) => {
    try {
      client.setQueryData(["me"], await api<Me>("/auth/login", "POST", values));
      navigate(from, { replace: true });
    } catch (e) {
      setError("root", { message: (e as Error).message });
    }
  });
  return (
    <main className="grid min-h-screen place-items-center bg-sidebar p-4">
      <form onSubmit={submit} noValidate className="panel w-full max-w-sm space-y-4 p-6">
        <h1 className="text-2xl font-bold">Sign in</h1>
        <label className="block">Email
          <input className="input mt-1" type="email" autoComplete="username" {...register("email")} />
          <span className="text-sm text-danger">{errors.email?.message}</span>
        </label>
        <label className="block">Password
          <input className="input mt-1" type="password" autoComplete="current-password" {...register("password")} />
          <span className="text-sm text-danger">{errors.password?.message}</span>
        </label>
        {errors.root && <p role="alert" className="text-danger">{errors.root.message}</p>}
        <button className="btn w-full" disabled={isSubmitting}>Sign in</button>
        <Link to="/reset-password" className="block text-primary underline">Forgot your password?</Link>
      </form>
    </main>
  );
}
