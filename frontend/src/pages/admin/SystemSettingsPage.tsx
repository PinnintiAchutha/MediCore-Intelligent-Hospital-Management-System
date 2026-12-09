import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { PageHeader } from "../../components/PageHeader";
import { StatusBadge } from "../../components/StatusBadge";
import { Tabs } from "../../components/Tabs";

export const SystemSettingsPage: React.FC = () => {
  const [tab, setTab] = useState<"configs" | "policies" | "templates">("configs");
  const [configs, setConfigs] = useState<Array<Record<string, unknown>>>([]);
  const [policies, setPolicies] = useState<Array<Record<string, unknown>>>([]);
  const [templates, setTemplates] = useState<Array<Record<string, unknown>>>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [cfgForm, setCfgForm] = useState({ key: "", category: "GENERAL", description: "", valueText: "{}" });

  const loadAll = async () => {
    setLoading(true);
    try {
      const [c, p, t] = await Promise.all([
        api.get("/hospitals/configurations/"),
        api.get("/auth/policies/").catch(() => ({ data: { results: [] } })),
        api.get("/notifications/templates/").catch(() => ({ data: { results: [] } })),
      ]);
      setConfigs(c.data.results ?? []);
      setPolicies(p.data.results ?? []);
      setTemplates(t.data.results ?? []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const saveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    let parsed: Record<string, unknown> = {};
    try {
      parsed = JSON.parse(cfgForm.valueText);
    } catch {
      parsed = { value: cfgForm.valueText };
    }
    await api.post("/hospitals/configurations/", {
      key: cfgForm.key,
      category: cfgForm.category,
      description: cfgForm.description,
      value_json: parsed,
    });
    setModalOpen(false);
    loadAll();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="System Configuration, RBAC Policies & Notification Templates"
        subtitle="Manage runtime settings, database permission matrices, and alert templates"
        actions={
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white"
          >
            <Plus className="h-4 w-4" /> Add Configuration
          </button>
        }
      />

      <Tabs
        activeKey={tab}
        onChange={(k) => setTab(k as "configs" | "policies" | "templates")}
        tabs={[
          { key: "configs", label: "System Settings", badge: configs.length },
          { key: "policies", label: "RBAC Policies", badge: policies.length },
          { key: "templates", label: "Notification Templates", badge: templates.length },
        ]}
      />

      {tab === "configs" && (
        <DataTable
          title="Runtime Configurations"
          loading={loading}
          data={configs}
          columns={[
            { key: "category", header: "Category" },
            { key: "key", header: "Key" },
            { key: "description", header: "Description" },
            { key: "is_sensitive", header: "Sensitive", render: (r) => <StatusBadge status={r.is_sensitive ? "HIGH" : "ACTIVE"} /> },
          ]}
        />
      )}

      {tab === "policies" && (
        <DataTable
          title="RBAC Role Permission Matrix"
          loading={loading}
          data={policies}
          columns={[
            { key: "role", header: "Role" },
            { key: "module_name", header: "Module" },
            { key: "can_view", header: "View", render: (r) => String(r.can_view) },
            { key: "can_create", header: "Create", render: (r) => String(r.can_create) },
            { key: "can_update", header: "Update", render: (r) => String(r.can_update) },
            { key: "can_delete", header: "Delete", render: (r) => String(r.can_delete) },
          ]}
        />
      )}

      {tab === "templates" && (
        <DataTable
          title="Notification Templates"
          loading={loading}
          data={templates}
          columns={[
            { key: "code", header: "Code" },
            { key: "channel", header: "Channel" },
            { key: "subject_template", header: "Subject" },
          ]}
        />
      )}

      <Modal open={modalOpen} title="Add System Configuration" onClose={() => setModalOpen(false)}>
        <form onSubmit={saveConfig} className="space-y-4">
          <input
            required
            placeholder="Config Key"
            value={cfgForm.key}
            onChange={(e) => setCfgForm({ ...cfgForm, key: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={cfgForm.category}
            onChange={(e) => setCfgForm({ ...cfgForm, category: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="GENERAL">General</option>
            <option value="SECURITY">Security</option>
            <option value="CLINICAL">Clinical</option>
            <option value="BILLING">Billing</option>
            <option value="AI_ML">AI & ML</option>
          </select>
          <input
            placeholder="Description"
            value={cfgForm.description}
            onChange={(e) => setCfgForm({ ...cfgForm, description: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <textarea
            placeholder='JSON Value e.g. {"enabled": true}'
            value={cfgForm.valueText}
            onChange={(e) => setCfgForm({ ...cfgForm, valueText: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-xs"
          />
          <div className="flex justify-end">
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Save Setting
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
