import { lazy, Suspense, useState, useEffect, useRef } from "react";
import type { Staff, Session } from "./auth/session";
import {
  Routes,
  Route,
  NavLink,
  Navigate,
  Link,
  useLocation,
} from "react-router-dom";
import {
  Users,
  ChartColumn,
  Library,
  Upload,
  Timer,
  LayoutDashboard,
  BookOpen,
  ClipboardCheck,
  History,
  Menu,
  Sun,
  Moon,
  LogOut,
  ChevronDown,
  ShieldCheck,
  LockKeyhole,
  X,
  ArrowRight,
  KeyRound,
} from "lucide-react";
import { Learning } from "./learning/Learning";
import { Sessions } from "./overview/Sessions";
import { Brand, Confirm } from "../ui/shared";
const Bank = lazy(() => import("./bank/Bank"));
const Review = lazy(() => import("./review/Review"));
const Legal = lazy(() => import("./legal/Legal"));
const Imports = lazy(() => import("./imports/Imports"));
const StaffTools = lazy(() => import("./staff/StaffTools"));
const modules = [
  {
    path: "/users",
    label: "Users",
    permission: "accounts:manage",
    icon: Users,
    info: "Account lifecycle",
  },
  {
    path: "/analytics",
    label: "Analytics",
    permission: "analytics:read",
    icon: ChartColumn,
    info: "Aggregate reporting",
  },
  {
    path: "/editorial",
    label: "Editorial",
    permission: "content:write",
    icon: BookOpen,
    info: "Create drafts and submit content for independent review.",
  },
  {
    path: "/review",
    label: "Review",
    permission: "content:approve",
    icon: ClipboardCheck,
    info: "Review submissions and make independent publication decisions.",
  },
  {
    path: "/audit",
    label: "Audit",
    permission: "audit:read",
    icon: History,
    info: "Inspect the history of editorial decisions.",
  },
];
export function Shell({ staff, auth }: { staff: Staff; auth: Session }) {
  const [drawer, toggle] = useState(false),
    [menu, show] = useState(false),
    [modal, confirm] = useState(false),
    [busy, setBusy] = useState(false);
  const [dark, setDark] = useState(
    () => localStorage.getItem("theme") === "dark",
  );
  const opener = useRef<HTMLButtonElement>(null);
  const closer = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const media = matchMedia("(min-width: 1024px)");
    const resize = () => toggle(false);
    media.addEventListener("change", resize);
    return () => media.removeEventListener("change", resize);
  }, []);
  useEffect(() => {
    if (!drawer) return;
    closer.current?.focus();
    return () => opener.current?.focus();
  }, [drawer]);
  const { pathname } = useLocation();
  const canLearn = staff.permissions.some((p) =>
    ["content:write", "content:approve"].includes(p),
  );
  const allowed = modules.filter(
    (m) =>
      staff.permissions.includes(m.permission) ||
      (m.path === "/review" && canLearn),
  );
  const name = staff.role[0].toUpperCase() + staff.role.slice(1);
  useEffect(() => {
    const close = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        toggle(false);
        show(false);
      }
    };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, []);
  // Keep revocation checks active on permission previews as well as the overview.
  useEffect(() => {
    if (pathname === "/" || busy) return;
    const controller = new AbortController();
    const check = () => {
      void auth.list(controller.signal).catch(() => {
        /* Session owns expiry. */
      });
    };
    const timer = setInterval(check, 60000);
    window.addEventListener("focus", check);
    return () => {
      clearInterval(timer);
      controller.abort();
      window.removeEventListener("focus", check);
    };
  }, [auth, pathname, busy]);
  const nav = (
    <>
      <div className="row">
        <Brand />
        <button
          className="lg:hidden"
          ref={closer}
          aria-label="Close navigation"
          onClick={() => toggle(false)}
        >
          <X />
        </button>
      </div>
      <div className="eyebrow mt-12 mb-3">Workspace</div>
      <nav aria-label="Administration" onClick={() => toggle(false)}>
        <NavLink to="/">
          <LayoutDashboard />
          Overview
        </NavLink>
        {canLearn && (
          <>
            {" "}
            <NavLink to="/editorial">
              <BookOpen />
              Learning content
            </NavLink>
            <NavLink to="/legal">
              <Library />
              Legal and sources
            </NavLink>
            <NavLink to="/questions">
              <Library />
              Question bank
            </NavLink>
            <NavLink to="/specifications">
              <Timer />
              Examinations
            </NavLink>
          </>
        )}
        {staff.permissions.includes("content:write") && (
          <NavLink to="/imports">
            <Upload />
            Bulk imports
          </NavLink>
        )}
        {allowed
          .filter((m) => m.path !== "/editorial")
          .map((m) => (
            <NavLink key={m.path} to={m.path}>
              <m.icon />
              {m.label}
            </NavLink>
          ))}
      </nav>
      <div className="mt-auto border-t border-white/15 pt-5 flex gap-3">
        <ShieldCheck />
        <div>
          Staff workspace
          <div className="text-slate-300 text-xs mt-1">
            Canada · Administration
          </div>
        </div>
      </div>
    </>
  );
  return (
    <div className={"shell " + (dark ? "dark" : "")}>
      {drawer && (
        <button
          className="shade"
          aria-label="Dismiss navigation"
          onClick={() => toggle(false)}
        />
      )}
      <aside className={drawer ? "open" : ""}>{nav}</aside>
      <div className="workspace" inert={drawer}>
        <header>
          <button
            className="lg:hidden"
            ref={opener}
            aria-expanded={drawer}
            aria-label="Open navigation"
            onClick={() => toggle(true)}
          >
            <Menu />
          </button>
          <span className="hidden sm:block">Administration</span>
          <span className="grow" />
          <button
            aria-label={dark ? "Light theme" : "Dark theme"}
            onClick={() => {
              setDark(!dark);
              localStorage.setItem("theme", dark ? "light" : "dark");
            }}
          >
            {dark ? <Sun /> : <Moon />}
          </button>
          <div
            className="relative"
            onBlur={(e) => {
              if (!e.currentTarget.contains(e.relatedTarget)) show(false);
            }}
          >
            <button
              aria-expanded={menu}
              aria-label="Account menu"
              onClick={() => show(!menu)}
            >
              <b className="avatar">{name[0]}</b>
              {name}
              <ChevronDown size={16} />
            </button>
            {menu && (
              <div className="popover card">
                <p>Staff ID · {staff.user_id.slice(0, 8)}</p>
                <button
                  onClick={() => {
                    show(false);
                    confirm(true);
                  }}
                >
                  <LogOut size={17} />
                  Sign out
                </button>
              </div>
            )}
          </div>
        </header>
        <main key={pathname}>
          {busy ? (
            <p role="status">Signing out…</p>
          ) : (
            <Routes>
              <Route
                path="/"
                element={
                  <>
                    <div className="hero">
                      <div className="eyebrow">CitizenPath Canada</div>
                      <h1>Workspace overview</h1>
                      <p>
                        Signed in as <strong>{name}</strong>
                      </p>
                    </div>
                    {staff.permissions.includes("analytics:read") ? (
                      <Suspense
                        fallback={<p role="status">Loading operations…</p>}
                      >
                        <StaffTools auth={auth} staff={staff} section="/" />
                      </Suspense>
                    ) : (
                      <div className="grid gap-4 md:grid-cols-3 my-5">
                        {[
                          [
                            "My access",
                            allowed[0]?.label ?? "Unavailable",
                            KeyRound,
                          ],
                          ["Published lessons", "Unavailable", BookOpen],
                          ["Pending reviews", "Unavailable", ClipboardCheck],
                        ].map(([label, value, Icon]) => (
                          <div className="card metric" key={String(label)}>
                            <Icon size={20} />
                            <p>{String(label)}</p>
                            <h2>{String(value)}</h2>
                          </div>
                        ))}
                      </div>
                    )}
                    {staff.permissions.includes("sessions:manage") && (
                      <Sessions staff={staff} auth={auth} />
                    )}
                  </>
                }
              />
              <Route
                path="/imports"
                element={
                  staff.permissions.includes("content:write") ? (
                    <Suspense fallback={<p role="status">Loading imports…</p>}>
                      <Imports auth={auth} staff={staff} />
                    </Suspense>
                  ) : (
                    <section className="card">
                      <h1>Access denied</h1>
                      <Link to="/">Back to overview</Link>
                    </section>
                  )
                }
              />
              {(["questions", "specifications", "legal"] as const).map(
                (section) => (
                  <Route
                    key={section}
                    path={"/" + section}
                    element={
                      canLearn ? (
                        <Suspense
                          fallback={<p role="status">Loading workspace…</p>}
                        >
                          {section === "legal" ? (
                            <Legal staff={staff} auth={auth} />
                          ) : (
                            <Bank staff={staff} auth={auth} section={section} />
                          )}
                        </Suspense>
                      ) : (
                        <section className="card">
                          <h1>Access denied</h1>
                          <Link to="/">Back to overview</Link>
                        </section>
                      )
                    }
                  />
                ),
              )}
              {modules.map((m) => (
                <Route
                  key={m.path}
                  path={m.path}
                  element={
                    allowed.includes(m) &&
                    ["/audit", "/analytics", "/users"].includes(m.path) ? (
                      <Suspense
                        fallback={<p role="status">Loading staff workspace…</p>}
                      >
                        <StaffTools
                          auth={auth}
                          staff={staff}
                          section={m.path}
                        />
                      </Suspense>
                    ) : m.path === "/review" && canLearn ? (
                      <Suspense fallback={<p>Loading review…</p>}>
                        <Review staff={staff} auth={auth} />
                      </Suspense>
                    ) : m.path === "/editorial" && canLearn ? (
                      <Learning staff={staff} auth={auth} />
                    ) : (
                      <section className="card module">
                        {allowed.includes(m) ? (
                          <>
                            <m.icon />
                            <h1>{m.label}</h1>
                            <p>{m.info}</p>
                            <p>
                              Planned workspace. No actions are available yet.
                            </p>
                          </>
                        ) : (
                          <>
                            <LockKeyhole />
                            <h1>Access denied</h1>
                            <p>
                              Your staff role does not grant access to this
                              area.
                            </p>
                          </>
                        )}
                        <Link to="/">
                          Back to overview <ArrowRight size={17} />
                        </Link>
                      </section>
                    )
                  }
                />
              ))}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          )}
        </main>
      </div>
      {modal && (
        <Confirm
          close={() => confirm(false)}
          confirm={() => {
            confirm(false);
            setBusy(true);
            void auth.logout();
          }}
        />
      )}
    </div>
  );
}
