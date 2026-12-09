import React, { useEffect, useState } from "react";
import { Plus, Unlock } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { PageHeader } from "../../components/PageHeader";
import { StatusBadge } from "../../components/StatusBadge";
import { Tabs } from "../../components/Tabs";

export const HospitalsAdminPage: React.FC = () => {
  const [tab, setTab] = useState<"hospitals" | "departments" | "configs" | "users">("hospitals");
  const [hospitals, setHospitals] = useState<Array<Record<string, unknown>>>([]);
  const [departments, setDepartments] = useState<Array<Record<string, unknown>>>([]);
  const [configs, setConfigs] = useState<Array<Record<string, unknown>>>([]);
  const [users, setUsers] = useState<Array<Record<string, unknown>>>([]);
  const [loading, setLoading] = useState(true);
  const [deptModal, setDeptModal] = useState(false);
  const [userModal, setUserModal] = useState(false);
  const [deptForm, setDeptForm] = useState({ code: "", name: "", department_type: "CLINICAL", head_name: "", floor: "" });
  const [userForm, setUserForm] = useState({
    email: "",
    password: "MediCore@2026!",
    first_name: "",
    last_name: "",
    role: "doctor",
  });

  const loadData = async () => {
    setLoading(true);
    try {
      const [h, d, c, u] = await Promise.all([
        api.get("/hospitals/hospitals/"),
        api.get("/hospitals/departments/"),
        api.get("/hospitals/configurations/"),
        api.get("/auth/users/").catch(() => ({ data: { results: [] } })),
      ]);
      setHospitals(h.data.results ?? []);
      setDepartments(d.data.results ?? []);
      setConfigs(c.data.results ?? []);
      setUsers(u.data.results ?? []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const createDept = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/hospitals/departments/", deptForm);
    setDeptModal(false);
    setDeptForm({ code: "", name: "", department_type: "CLINICAL", head_name: "", floor: "" });
    loadData();
  };

  const createUser = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/auth/users/", userForm);
    setUserModal(false);
    loadData();
  };

  const unlockUser = async (id: string) => {
    await api.post(`/auth/users/${id}/unlock/`);
    loadData();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Multi-Hospital Network, Departments & User Governance"
        subtitle="Manage hospital facilities, clinical departments, runtime configuration, and RBAC accounts"
        actions={
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setDeptModal(true)}
              className="inline-flex items-center gap-1 rounded-lg bg-medicore-600 px-3 py-2 text-xs font-semibold text-white"
            >
              <Plus className="h-4 w-4" /> Add Department
            </button>
            <button
              type="button"
              onClick={() => setUserModal(true)}
              className="inline-flex items-center gap-1 rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white"
            >
              <Plus className="h-4 w-4" /> Create Staff User
            </button>
          </div>
        }
      />

      <Tabs
        activeKey={tab}
        onChange={(k) => setTab(k as "hospitals" | "departments" | "configs" | "users")}
        tabs={[
          { key: "hospitals", label: "Hospitals", badge: hospitals.length },
          { key: "departments", label: "Departments", badge: departments.length },
          { key: "configs", label: "System Config", badge: configs.length },
          { key: "users", label: "Users & RBAC", badge: users.length },
        ]}
      />

      {tab === "hospitals" && (
        <DataTable
          title="Multi-Hospital Network"
          loading={loading}
          data={hospitals}
          columns={[
            { key: "code", header: "Code" },
            { key: "name", header: "Hospital Name" },
            { key: "hospital_type", header: "Type" },
            { key: "city", header: "City" },
            { key: "bed_capacity", header: "Beds" },
            { key: "accreditation", header: "Accreditation" },
          ]}
        />
      )}

      {tab === "departments" && (
        <DataTable
          title="Departments"
          loading={loading}
          data={departments}
          columns={[
            { key: "code", header: "Code" },
            { key: "name", header: "Department" },
            { key: "department_type", header: "Type" },
            { key: "head_name", header: "Head" },
            { key: "floor", header: "Floor" },
          ]}
        />
      )}

      {tab === "configs" && (
        <DataTable
          title="System Configuration"
          loading={loading}
          data={configs}
          columns={[
            { key: "category", header: "Category" },
            { key: "key", header: "Key" },
            { key: "description", header: "Description" },
            {
              key: "is_sensitive",
              header: "Sensitive",
              render: (r) => <StatusBadge status={r.is_sensitive ? "HIGH" : "ACTIVE"} />,
            },
          ]}
        />
      )}

      {tab === "users" && (
        <DataTable
          title="User Directory & Account Unlock"
          loading={loading}
          data={users}
          columns={[
            { key: "full_name", header: "Name" },
            { key: "email", header: "Email" },
            { key: "role", header: "Role", render: (r) => <StatusBadge status={String(r.role)} /> },
            { key: "hospital_name", header: "Hospital" },
            {
              key: "actions",
              header: "Security",
              render: (r) => (
                <button
                  type="button"
                  onClick={() => unlockUser(String(r.id))}
                  className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs"
                >
                  <Unlock className="h-3.5 w-3.5" /> Reset Lock
                </button>
              ),
            },
          ]}
        />
      )}

      <Modal open={deptModal} title="Add Hospital Department" onClose={() => setDeptModal(false)}>
        <form onSubmit={createDept} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <input
              required
              placeholder="Code (e.g. NEUR)"
              value={deptForm.code}
              onChange={(e) => setDeptForm({ ...deptForm, code: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Name"
              value={deptForm.name}
              onChange={(e) => setDeptForm({ ...deptForm, name: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <select
            value={deptForm.department_type}
            onChange={(e) => setDeptForm({ ...deptForm, department_type: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="CLINICAL">Clinical</option>
            <option value="SURGICAL">Surgical</option>
            <option value="DIAGNOSTIC">Diagnostic</option>
            <option value="EMERGENCY">Emergency</option>
            <option value="PHARMACY">Pharmacy</option>
          </select>
          <input
            placeholder="Department Head Name"
            value={deptForm.head_name}
            onChange={(e) => setDeptForm({ ...deptForm, head_name: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex justify-end">
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Create Department
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={userModal} title="Create Staff Account" onClose={() => setUserModal(false)}>
        <form onSubmit={createUser} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <input
              required
              placeholder="First Name"
              value={userForm.first_name}
              onChange={(e) => setUserForm({ ...userForm, first_name: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Last Name"
              value={userForm.last_name}
              onChange={(e) => setUserForm({ ...userForm, last_name: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <input
            type="email"
            required
            placeholder="Email"
            value={userForm.email}
            onChange={(e) => setUserForm({ ...userForm, email: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={userForm.role}
            onChange={(e) => setUserForm({ ...userForm, role: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="hospital_admin">Hospital Admin</option>
            <option value="doctor">Doctor</option>
            <option value="nurse">Nurse</option>
            <option value="receptionist">Receptionist</option>
            <option value="pharmacist">Pharmacist</option>
            <option value="lab_tech">Lab Tech</option>
            <option value="accountant">Accountant</option>
            <option value="hr_manager">HR Manager</option>
          </select>
          <div className="flex justify-end">
            <button type="submit" className="rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white">
              Create User
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
