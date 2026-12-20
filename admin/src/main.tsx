import { createRoot } from "react-dom/client";
import { useSyncExternalStore } from "react";
import { BrowserRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Session } from "./features/auth/session";
import { SignIn } from "./features/auth/Login";
import { Notice } from "./ui/shared";
import { Shell } from "./features/Shell";
import "./style.css";
const cache = new QueryClient({
  defaultOptions: {
    // Editorial decisions must never wait in an offline queue.
    mutations: { retry: false, networkMode: "always" },
    queries: {
      retry: false,
      refetchOnWindowFocus: "always",
      networkMode: "always",
    },
  },
});
const channel = new BroadcastChannel("cp-admin-session");
const auth = new Session(
  () => cache.clear(),
  () => channel.postMessage("changed"),
);
channel.onmessage = () =>
  auth.reset("Session changed in another tab. Reload to reconnect.");
window.addEventListener("pageshow", (e) => {
  if (e.persisted) location.reload();
});
function App() {
  const state = useSyncExternalStore(auth.subscribe, auth.snapshot);
  if (state.status === "loading")
    return (
      <main className="login" role="status">
        Checking staff access…
      </main>
    );
  if (state.status === "failed")
    return (
      <main className="login">
        <Notice retry={() => auth.restore()}>{state.message}</Notice>
      </main>
    );
  if (state.status === "guest")
    return <SignIn submit={(v) => auth.login(v)} message={state.message} />;
  return <Shell auth={auth} staff={state.staff} />;
}
void auth.restore();
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={cache}>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
);
