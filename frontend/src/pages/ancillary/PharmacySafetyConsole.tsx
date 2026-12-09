import React, { useEffect, useState } from "react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { PageHeader } from "../../components/PageHeader";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";

export const PharmacySafetyConsole: React.FC = () => {
  const [abcData, setAbcData] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      setLoading(true);
      try {
        const res = await api.get("/analytics/pharmacy-abc-ved/");
        setAbcData(res.data);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const items = (abcData?.items || []) as Array<Record<string, unknown>>;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Pharmacy ABC/VED Inventory Classification Matrix"
        subtitle="Value-based ABC and clinical criticality VED segmentation across hospital formulary"
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard title="Total Formulary SKUs" value={Number(abcData?.total_skus ?? 0)} accent="blue" />
        <StatCard
          title="Total Stock Value"
          value={`$${Number(abcData?.total_inventory_value ?? 0).toLocaleString()}`}
          accent="emerald"
        />
        <StatCard title="Low Stock SKUs" value={Number(abcData?.low_stock_skus ?? 0)} accent="rose" />
      </div>

      <DataTable
        title="ABC/VED Formulary Classification"
        loading={loading}
        data={items}
        columns={[
          { key: "sku", header: "SKU" },
          { key: "name", header: "Medicine" },
          { key: "category", header: "Category" },
          { key: "current_stock", header: "Stock" },
          { key: "stock_value", header: "Value ($)" },
          { key: "abc_ved_matrix", header: "ABC/VED", render: (r) => <StatusBadge status={String(r.abc_ved_matrix)} /> },
        ]}
      />
    </div>
  );
};
