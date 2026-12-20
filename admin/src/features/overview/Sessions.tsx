import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ChevronLeft,
  ChevronRight,
  Search,
  Monitor,
  RefreshCw,
} from "lucide-react";
import type { Staff, Session } from "../auth/session";
import { Notice } from "../../ui/shared";
export function Sessions({ staff, auth }: { staff: Staff; auth: Session }) {
  const [q, search] = useState(""),
    [filter, setFilter] = useState("all"),
    [page, setPage] = useState(0);
  const { data, error, isFetching, refetch } = useQuery({
    queryKey: ["sessions", staff.session_id],
    queryFn: ({ signal }) => auth.list(signal),
    refetchInterval: 60000,
  });
  const matches = (data ?? [])
    .map((row) => ({
      id: row.id,
      current: row.id === staff.session_id,
      date: new Date(row.created).toLocaleString(),
    }))
    .filter(
      (row) =>
        (filter === "all" || row.current === (filter === "current")) &&
        (row.date + " " + row.id.slice(0, 8))
          .toLowerCase()
          .includes(q.trim().toLowerCase()),
    );
  const pages = Math.max(1, Math.ceil(matches.length / 5)),
    index = Math.min(page, pages - 1);
  return (
    <section className="card">
      <div className="row">
        <div>
          <h2>My sessions</h2>
          <p>Active sign-ins for your account</p>
        </div>
        <button
          onClick={() => refetch()}
          disabled={isFetching}
          aria-label="Refresh sessions"
        >
          <RefreshCw size={17} className={isFetching ? "animate-spin" : ""} />
        </button>
      </div>
      <div className="tools">
        <label className="relative grow">
          <Search size={17} className="absolute left-3 top-3" />
          <input
            aria-label="Search sessions"
            placeholder="Search by ID or date"
            value={q}
            onChange={(e) => {
              search(e.target.value);
              setPage(0);
            }}
          />
        </label>
        <select
          value={filter}
          aria-label="Filter sessions"
          onChange={(e) => {
            setFilter(e.target.value);
            setPage(0);
          }}
        >
          <option value="all">All sessions</option>
          <option value="current">Current</option>
          <option value="other">Other</option>
        </select>
      </div>
      {error ? (
        <Notice retry={() => refetch()}>Could not load sessions.</Notice>
      ) : !data ? (
        <p role="status">Loading sessions…</p>
      ) : !matches.length ? (
        <p className="py-8 text-center" role="status">
          No matching sessions.
        </p>
      ) : (
        <>
          <table aria-label="My active sessions">
            <thead>
              <tr>
                <th>Session ID</th>
                <th>Signed in</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {matches.slice(index * 5, index * 5 + 5).map((r) => (
                <tr key={r.id}>
                  <td>
                    <Monitor size={17} className="inline mr-2" />
                    <code>{r.id.slice(0, 8)}</code>
                  </td>
                  <td>{r.date}</td>
                  <td>
                    <span className="badge">
                      {r.current ? "Current" : "Active"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="row mt-4">
            <small role="status">
              {matches.length} {matches.length === 1 ? "session" : "sessions"}
            </small>
            <div className="flex items-center gap-2">
              <button
                disabled={!index}
                aria-label="Previous page"
                onClick={() => setPage(index - 1)}
              >
                <ChevronLeft size={16} />
              </button>
              {index + 1} / {pages}
              <button
                disabled={index + 1 >= pages}
                aria-label="Next page"
                onClick={() => setPage(index + 1)}
              >
                <ChevronRight size={16} />
              </button>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
