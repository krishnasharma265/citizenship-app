import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { ShieldCheck } from "lucide-react";
import { loginSchema, type Login } from "./session";
import { Brand, Notice } from "../../ui/shared";
export function SignIn({
  submit,
  message,
}: {
  submit: (values: Login) => Promise<void>;
  message?: string;
}) {
  const {
    register,
    handleSubmit,
    resetField,
    formState: { errors, isSubmitting },
  } = useForm<Login>({ resolver: zodResolver(loginSchema) });
  return (
    <main className="login">
      <form
        className="card"
        onSubmit={handleSubmit(async (data) => {
          resetField("password");
          resetField("otp");
          await submit(data);
        })}
        noValidate
      >
        <Brand />
        <h1>Staff sign in</h1>
        <p>Use your CitizenPath staff account.</p>
        {message && <Notice>{message}</Notice>}
        {(["email", "password", "otp"] as const).map((key, i) => (
          <label key={key}>
            {["Email address", "Password", "Authenticator code"][i]}
            <input
              {...register(key)}
              type={["email", "password", "text"][i]}
              inputMode={i === 2 ? "numeric" : undefined}
              autoComplete={
                ["username", "current-password", "one-time-code"][i]
              }
              required
              aria-invalid={!!errors[key]}
            />
            {errors[key] && <span role="alert">{errors[key].message}</span>}
          </label>
        ))}
        <button className="primary w-full" disabled={isSubmitting}>
          <ShieldCheck size={19} />
          {isSubmitting ? "Signing in…" : "Sign in"}
        </button>
      </form>
    </main>
  );
}
