import React, { useEffect, useState } from "react";
import { Bell, CheckCheck, Plus, RefreshCw, Trash2 } from "lucide-react";
import { api } from "../../api/client";
import { StatCard } from "../../components/StatCard";
import { DataTable, Column } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { StatusBadge } from "../../components/StatusBadge";

interface NotificationRow {
  id: string;
  title: string;
  message: string;
  channel: string;
  priority: string;
  is_read: boolean;
  created_at?: string;
}

interface TemplateRow {
  id: string;
  code: string;
  name: string;
  channel: string;
  subject_template: string;
  body_template: string;
  is_active: boolean;
}

export const NotificationsCenterPage: React.FC = () => {
  const [notifications, setNotifications] = useState<NotificationRow[]>([]);
  const [templates, setTemplates] = useState<TemplateRow[]>([]);
  const [unreadCount, setUnreadCount] = useState<number>(0);
  const [filterMode, setFilterMode] = useState<"ALL" | "UNREAD">("ALL");
  const [channelFilter, setChannelFilter] = useState<string>("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [templateModalOpen, setTemplateModalOpen] = useState(false);
  const [tplForm, setTplForm] = useState({
    code: "",
    name: "",
    channel: "IN_APP",
    subject_template: "",
    body_template: "",
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [notifRes, unreadRes, tplRes] = await Promise.all([
        api.get("/notifications/?page_size=50"),
        api.get("/notifications/unread_count/"),
        api.get("/notifications/templates/?page_size=50"),
      ]);
      const nList: NotificationRow[] = notifRes.data?.results ?? notifRes.data ?? [];
      setNotifications(Array.isArray(nList) ? nList : []);
      setUnreadCount(Number(unreadRes.data?.unread_count ?? 0));
      const tList: TemplateRow[] = tplRes.data?.results ?? tplRes.data ?? [];
      setTemplates(Array.isArray(tList) ? tList : []);
    } catch {
      setError("Failed to load notifications and templates.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, []);

  const markRead = async (id: string) => {
    await api.post(`/notifications/${id}/mark_read/`, {});
    await loadData();
  };

  const markAllRead = async () => {
    await api.post("/notifications/mark_all_read/", {});
    await loadData();
  };

  const createTemplate = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/notifications/templates/", tplForm);
    setTemplateModalOpen(false);
    setTplForm({ code: "", name: "", channel: "IN_APP", subject_template: "", body_template: "" });
    await loadData();
  };

  const deleteTemplate = async (id: string) => {
    await api.delete(`/notifications/templates/${id}/`);
    await loadData();
  };

  const filtered = notifications.filter((n) => {
    if (filterMode === "UNREAD" && n.is_read) return false;
    if (channelFilter !== "ALL" && n.channel !== channelFilter) return false;
    return true;
  });

  const notifColumns: Column<NotificationRow>[] = [
    { key: "title", header: "Subject", render: (r) => <span className="font-semibold text-slate-900">{r.title}</span> },
    { key: "message", header: "Message", render: (r) => <span className="text-xs text-slate-600">{r.message}</span> },
    { key: "channel", header: "Channel", render: (r) => <StatusBadge status={r.channel} /> },
    { key: "priority", header: "Priority", render: (r) => <StatusBadge status={r.priority} /> },
    {
      key: "is_read",
      header: "State",
      render: (r) => <StatusBadge status={r.is_read ? "READ" : "UNREAD"} />,
    },
    {
      key: "actions",
      header: "Action",
      render: (r) =>
        !r.is_read ? (
          <button
            type="button"
            onClick={() => void markRead(r.id)}
            className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-blue-700"
          >
            Mark Read
          </button>
        ) : (
          <span className="text-xs text-slate-400">Acknowledged</span>
        ),
    },
  ];

  const tplColumns: Column<TemplateRow>[] = [
    { key: "code", header: "Code", render: (r) => <span className="font-mono text-xs font-semibold">{r.code}</span> },
    { key: "name", header: "Template Name" },
    { key: "channel", header: "Channel", render: (r) => <StatusBadge status={r.channel} /> },
    { key: "subject_template", header: "Subject" },
    {
      key: "actions",
      header: "Delete",
      render: (r) => (
        <button
          type="button"
          onClick={() => void deleteTemplate(r.id)}
          className="inline-flex items-center gap-1 rounded border border-rose-200 bg-rose-50 px-2 py-1 text-xs text-rose-700"
        >
          <Trash2 className="h-3 w-3" /> Remove
        </button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Notifications & Alert Templates</h1>
          <p className="text-sm text-slate-500">
            Unified clinical & operational inbox with configurable notification templates
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => void loadData()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700"
          >
            <RefreshCw className="h-4 w-4" /> Refresh
          </button>
          <button
            type="button"
            onClick={() => void markAllRead()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white"
          >
            <CheckCheck className="h-4 w-4" /> Mark All Read
          </button>
          <button
            type="button"
            onClick={() => setTemplateModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3 py-2 text-xs font-semibold text-white"
          >
            <Plus className="h-4 w-4" /> New Template
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard title="Total Messages" value={notifications.length} accent="blue" icon={<Bell className="h-5 w-5" />} />
        <StatCard title="Unread Alerts" value={unreadCount} accent={unreadCount > 0 ? "amber" : "emerald"} />
        <StatCard title="Active Templates" value={templates.length} accent="teal" />
      </div>

      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white p-3">
        <button
          type="button"
          onClick={() => setFilterMode("ALL")}
          className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${filterMode === "ALL" ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-700"}`}
        >
          All Messages
        </button>
        <button
          type="button"
          onClick={() => setFilterMode("UNREAD")}
          className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${filterMode === "UNREAD" ? "bg-amber-600 text-white" : "bg-slate-100 text-slate-700"}`}
        >
          Unread Only
        </button>
        <select
          aria-label="Filter channel"
          value={channelFilter}
          onChange={(e) => setChannelFilter(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
        >
          <option value="ALL">All Channels</option>
          <option value="IN_APP">IN_APP</option>
          <option value="EMAIL">EMAIL</option>
          <option value="SMS">SMS</option>
        </select>
      </div>

      <DataTable
        title="Notification Inbox"
        columns={notifColumns}
        data={filtered}
        loading={loading}
        error={error}
        emptyMessage="No matching notifications."
      />

      <DataTable
        title="Notification Templates"
        columns={tplColumns}
        data={templates}
        loading={loading}
        emptyMessage="No templates configured yet."
      />

      <Modal open={templateModalOpen} title="Create Notification Template" onClose={() => setTemplateModalOpen(false)}>
        <form onSubmit={(e) => void createTemplate(e)} className="space-y-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Template Code</label>
              <input
                required
                value={tplForm.code}
                onChange={(e) => setTplForm({ ...tplForm, code: e.target.value })}
                placeholder="e.g. LAB_CRITICAL_ALERT"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Channel</label>
              <select
                value={tplForm.channel}
                onChange={(e) => setTplForm({ ...tplForm, channel: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="IN_APP">IN_APP</option>
                <option value="EMAIL">EMAIL</option>
                <option value="SMS">SMS</option>
              </select>
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Name</label>
            <input
              required
              value={tplForm.name}
              onChange={(e) => setTplForm({ ...tplForm, name: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Subject Template</label>
            <input
              required
              value={tplForm.subject_template}
              onChange={(e) => setTplForm({ ...tplForm, subject_template: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Body Template</label>
            <textarea
              required
              rows={3}
              value={tplForm.body_template}
              onChange={(e) => setTplForm({ ...tplForm, body_template: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end">
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Save Template
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
