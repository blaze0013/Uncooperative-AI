import { useMemo, useState } from "react";
import type { SessionSummary } from "../api/types";
import Icon from "./Icon";

function getBucket(iso: string): "TODAY" | "YESTERDAY" | "EARLIER" {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "TODAY";
  const now = new Date();
  const startOfToday = new Date(
    now.getFullYear(),
    now.getMonth(),
    now.getDate(),
  );
  const startOfYesterday = new Date(startOfToday.getTime() - 86400000);
  if (d >= startOfToday) return "TODAY";
  if (d >= startOfYesterday) return "YESTERDAY";
  return "EARLIER";
}

const STATUS_LABEL: Record<SessionSummary["status"], string> = {
  solved: "Solved",
  in_progress: "In progress",
  abandoned: "Abandoned",
};

export default function HistorySidebar({
  sessions,
  activeId,
  collapsed,
  onToggleCollapse,
  onNewChallenge,
  onSelect,
  onRename,
  onDelete,
}: {
  sessions: SessionSummary[];
  activeId: string | null;
  collapsed: boolean;
  onToggleCollapse: () => void;
  onNewChallenge: () => void;
  onSelect: (id: string) => void;
  onRename: (id: string, title: string) => void;
  onDelete: (id: string) => void;
}) {
  const [query, setQuery] = useState("");
  const [menuOpenId, setMenuOpenId] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftTitle, setDraftTitle] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return sessions;
    return sessions.filter(
      (s) =>
        s.title.toLowerCase().includes(q) ||
        s.concepts.some((c) => c.toLowerCase().includes(q)) ||
        STATUS_LABEL[s.status].toLowerCase().includes(q),
    );
  }, [sessions, query]);

  const grouped = useMemo(() => {
    const groups: Record<"TODAY" | "YESTERDAY" | "EARLIER", SessionSummary[]> =
      {
        TODAY: [],
        YESTERDAY: [],
        EARLIER: [],
      };
    for (const s of filtered) {
      groups[getBucket(s.updated_at)].push(s);
    }
    return groups;
  }, [filtered]);

  const avgScore = useMemo(() => {
    if (sessions.length === 0) return 0;
    const total = sessions.reduce((acc, s) => acc + s.score, 0);
    return Math.round(total / sessions.length);
  }, [sessions]);

  if (collapsed) {
    return (
      <aside className="history-sidebar collapsed" aria-label="Session history">
        <button
          className="sidebar-collapse-btn"
          data-testid="sidebar-toggle"
          aria-label="Expand history sidebar"
          title="Expand history sidebar"
          onClick={onToggleCollapse}
        >
          <Icon name="sidebar" size={18} />
        </button>
      </aside>
    );
  }

  return (
    <aside className="history-sidebar" aria-label="Session history">
      <div className="sidebar-top">
        <div className="sidebar-brand">
          <span className="sidebar-logo">
            <Icon name="shieldMagnifier" size={18} />
            <strong>History</strong>
          </span>
          <button
            className="sidebar-collapse-btn"
            data-testid="sidebar-toggle"
            aria-label="Collapse history sidebar"
            title="Collapse history sidebar"
            onClick={onToggleCollapse}
          >
            <Icon name="sidebar" size={16} />
          </button>
        </div>
        <button
          className="button primary sidebar-new-btn"
          data-testid="new-challenge-btn"
          onClick={onNewChallenge}
        >
          + New Challenge
        </button>
        <label className="sidebar-search">
          <Icon name="search" size={14} />
          <input
            data-testid="search-sessions"
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search sessions"
            aria-label="Search sessions"
          />
        </label>
      </div>

      <div className="sidebar-list">
        {(["TODAY", "YESTERDAY", "EARLIER"] as const).map((bucket) => {
          const list = grouped[bucket];
          if (list.length === 0) return null;
          return (
            <div className="sidebar-group" key={bucket}>
              <div className="sidebar-group-label">{bucket}</div>
              {list.map((s) => {
                const isActive = s.id === activeId;
                const isMenuOpen = menuOpenId === s.id;
                const isEditing = editingId === s.id;
                return (
                  <div
                    key={s.id}
                    className={`history-card${isActive ? " active" : ""}`}
                    data-testid={`history-item-${s.id}`}
                  >
                    {isEditing ? (
                      <form
                        className="history-rename-form"
                        onSubmit={(e) => {
                          e.preventDefault();
                          const next = draftTitle.trim();
                          if (next) onRename(s.id, next);
                          setEditingId(null);
                        }}
                      >
                        <input
                          autoFocus
                          value={draftTitle}
                          maxLength={120}
                          onChange={(e) => setDraftTitle(e.target.value)}
                          onBlur={() => setEditingId(null)}
                          aria-label="Rename session"
                        />
                      </form>
                    ) : (
                      <button
                        className="history-card-btn"
                        onClick={() => {
                          setMenuOpenId(null);
                          onSelect(s.id);
                        }}
                      >
                        <div className="history-card-head">
                          <span className="history-title">{s.title}</span>
                        </div>
                        <div className="history-card-meta">
                          <span className={`status-chip ${s.status}`}>
                            {STATUS_LABEL[s.status]}
                          </span>
                          <span className="history-score">{s.score} pts</span>
                          {s.concepts[0] && (
                            <span className="history-tag">
                              {s.concepts[0].replaceAll("_", " ")}
                            </span>
                          )}
                        </div>
                      </button>
                    )}

                    <div className="history-menu-wrap">
                      <button
                        className="history-more-btn"
                        data-testid={`session-menu-${s.id}`}
                        aria-label={`Session actions for ${s.title}`}
                        onClick={(e) => {
                          e.stopPropagation();
                          setMenuOpenId(isMenuOpen ? null : s.id);
                        }}
                      >
                        <Icon name="more" size={14} />
                      </button>
                      {isMenuOpen && (
                        <div className="history-popover" role="menu">
                          <button
                            role="menuitem"
                            onClick={() => {
                              setMenuOpenId(null);
                              setDraftTitle(s.title);
                              setEditingId(s.id);
                            }}
                          >
                            <Icon name="edit" size={13} />
                            Rename
                          </button>
                          <button
                            role="menuitem"
                            className="danger"
                            onClick={() => {
                              setMenuOpenId(null);
                              onDelete(s.id);
                            }}
                          >
                            <Icon name="trash" size={13} />
                            Delete
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          );
        })}
        {filtered.length === 0 && (
          <p className="sidebar-empty">No matching sessions.</p>
        )}
      </div>

      <div className="sidebar-footer">
        <div className="profile-row">
          <span className="avatar-circle" aria-hidden="true">
            B
          </span>
          <div className="profile-info">
            <strong>Bibhas</strong>
            <small>
              Sessions: {sessions.length} · Avg score {avgScore}
            </small>
          </div>
        </div>
      </div>
    </aside>
  );
}
