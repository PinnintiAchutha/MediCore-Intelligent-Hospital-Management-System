import React, { useEffect, useState } from "react";
import { AlertTriangle, HeartPulse } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { PageHeader } from "../../components/PageHeader";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";

export const TriageAcuityConsole: React.FC = () => {
  const [visits, setVisits] = useState<Array<Record<string, unknown>>>([]);
  const [assessments, setAssessments] = useState<Array<Record<string, unknown>>>([]);
  const [loading, setLoading] = useState(true);

  const loadTriage = async () => {
    setLoading(true);
    try {
      const [v, a] = await Promise.all([
        api.get("/emergency/visits/"),
        api.get("/emergency/triage/"),
      ]);
      setVisits(v.data.results ?? []);
      setAssessments(a.data.results ?? []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTriage();
  }, []);

  const criticalCount = assessments.filter((a) => Number(a.esi_level) <= 2).length;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Emergency Triage & Acuity Priority Board"
        subtitle="ESI 1–5 acuity tracking, red-flag alerts, and emergency intake monitoring"
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard title="Active ER Visits" value={visits.length} accent="amber" icon={<HeartPulse className="h-5 w-5" />} />
        <StatCard title="ESI 1-2 Critical Cases" value={criticalCount} accent="rose" icon={<AlertTriangle className="h-5 w-5" />} />
        <StatCard title="Total Triage Assessments" value={assessments.length} accent="blue" />
      </div>

      <DataTable
        title="Priority Triage Assessments (Sorted by Acuity)"
        loading={loading}
        data={[...assessments].sort((a, b) => Number(a.esi_level) - Number(b.esi_level))}
        columns={[
          {
            key: "esi_level",
            header: "ESI Acuity",
            render: (r) => <StatusBadge status={Number(r.esi_level) <= 2 ? "CRITICAL" : "SCHEDULED"} />,
          },
          { key: "pain_score", header: "Pain Score" },
          { key: "red_flags", header: "Red Flags" },
          { key: "triage_notes", header: "Clinical Notes" },
        ]}
      />
    </div>
  );
};
