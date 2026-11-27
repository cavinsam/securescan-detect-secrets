"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { ShieldCheck } from "lucide-react";

export default function LoginPage() {
  const router = useRouter();
  const [error, setError] = useState("");
  const submit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    if (!form.get("email") || !form.get("password")) {
      setError("Enter your email and password.");
      return;
    }
    router.push("/");
  };
  return (
    <main className="flex min-h-screen items-center justify-center bg-bg p-4">
      <div className="w-full max-w-md rounded-xl border border-border bg-surface p-6 shadow-sm sm:p-8">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-primary text-white"><ShieldCheck className="h-6 w-6" /></div>
          <div><h1 className="text-xl font-bold">SecureScan</h1><p className="text-xs text-text-muted">CYBER-137 operator access</p></div>
        </div>
        {error ? <div role="alert" className="mb-4 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-danger">{error}</div> : null}
        <form onSubmit={submit} className="space-y-4" noValidate>
          <div><label htmlFor="email" className="mb-1.5 block text-sm font-medium">Email</label><input id="email" name="email" type="email" autoComplete="email" className="h-10 w-full rounded-md border border-border-strong px-3 text-sm" /></div>
          <div><label htmlFor="password" className="mb-1.5 block text-sm font-medium">Password</label><input id="password" name="password" type="password" autoComplete="current-password" className="h-10 w-full rounded-md border border-border-strong px-3 text-sm" /></div>
          <button type="submit" className="h-11 w-full rounded-md bg-primary text-sm font-semibold text-white">Sign in</button>
        </form>
        <p className="mt-5 text-center text-xs text-text-subtle">Use of this system is restricted to authorized researchers and operators.</p>
      </div>
    </main>
  );
}
