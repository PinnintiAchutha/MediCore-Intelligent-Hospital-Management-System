import React, { useEffect, useState } from "react";
import { FlaskConical, Scan } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { PageHeader } from "../../components/PageHeader";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";

export const LabAndImagingWorkbench: React.FC = () => {
  const [labs, setLabs] = useState<Array<Record<string, unknown>>>([]);
  const [rads, setRads] = useState<Array<Record<string, unknown>>>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      setLoading(true);
      try {
        const [l, r] = await Promise.all([api.get("/laboratory/orders/"), api.get("/radiology/orders/")]);
        setLabs(l.data.results ?? []);
        setRads(r.data.results ?? []);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const statCount = labs.filter((l) => l.priority === "STAT").length + rads.filter((r) => r.priority === "STAT").length;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Unified Diagnostics & STAT Orders Workbench"
        subtitle="Cross-department tracking for urgent Laboratory and Radiology turnaround"
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard title="Active Lab Orders" value={labs.length} accent="blue" icon={<FlaskConical className="h-5 w-5" />} />
        <StatCard title="Active Radiology Orders" value={rads.length} accent="teal" icon={<Scan className="h-5 w-5" />} />
        <StatCard title="STAT Priority Orders" value={statCount} accent="rose" />
      </div>

      <DataTable
        title="Laboratory Queue"
        loading={loading}
        data={labs}
        columns={[
          { key: "order_number", header: "Order #" },
          { key: "test_name", header: "Test" },
          { key: "priority", header: "Priority", render: (r) => <StatusBadge status={String(r.priority)} /> },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
        ]}
      />

      <DataTable
        title="Radiology Queue"
        loading={loading}
        data={rads}
        columns={[
          { key: "order_number", header: "Order #" },
          { key: "modality", header: "Modality" },
          { key: "body_part", header: "Body Part" },
          { key: "priority", header: "Priority", render: (r) => <StatusBadge status={String(r.priority)} /> },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
        ]}
      />
    </div>
  );
};
