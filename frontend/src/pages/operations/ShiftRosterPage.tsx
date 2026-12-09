import React, { useEffect, useState } from "react";
import { Clock, Users } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { PageHeader } from "../../components/PageHeader";
import { SearchFilterBar } from "../../components/SearchFilterBar";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";

export const ShiftRosterPage: React.FC = () => {
  const [shifts, setShifts] = useState<Array<Record<string, unknown>>>([]);
  const [attendance, setAttendance] = useState<Array<Record<string, unknown>>>([]);
  const [shiftFilter, setShiftFilter] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  const loadRoster = async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (shiftFilter) params.shift_name = shiftFilter;
      if (search) params.search = search;
      const [s, a] = await Promise.all([
        api.get("/hr/shifts/", { params }),
        api.get("/hr/attendance/", { params: search ? { search } : {} }),
      ]);
      setShifts(s.data.results ?? []);
      setAttendance(a.data.results ?? []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRoster();
  }, [shiftFilter, search]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Staff Shift Roster & Daily Attendance Board"
        subtitle="Monitor morning, evening, night, and on-call clinical coverage across units"
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard title="Scheduled Shifts" value={shifts.length} accent="blue" icon={<Clock className="h-5 w-5" />} />
        <StatCard title="Attendance Logs" value={attendance.length} accent="teal" icon={<Users className="h-5 w-5" />} />
        <StatCard
          title="Present Staff"
          value={attendance.filter((a) => a.status === "PRESENT").length}
          accent="emerald"
        />
      </div>

      <SearchFilterBar
        search={search}
        onSearchChange={setSearch}
        searchPlaceholder="Search staff code, email, or unit..."
        filters={[
          {
            key: "shift",
            label: "Shift",
            value: shiftFilter,
            onChange: setShiftFilter,
            options: [
              { label: "Morning", value: "MORNING" },
              { label: "Evening", value: "EVENING" },
              { label: "Night", value: "NIGHT" },
              { label: "On Call", value: "ON_CALL" },
            ],
          },
        ]}
        onReset={() => {
          setSearch("");
          setShiftFilter("");
        }}
      />

      <DataTable
        title="Duty Shift Roster"
        loading={loading}
        data={shifts}
        columns={[
          { key: "staff_code", header: "Emp Code" },
          { key: "staff_name", header: "Staff Member" },
          { key: "shift_name", header: "Shift", render: (r) => <StatusBadge status={String(r.shift_name)} /> },
          { key: "shift_date", header: "Date" },
          { key: "start_time", header: "Start" },
          { key: "end_time", header: "End" },
          { key: "ward_or_dept", header: "Assigned Unit" },
        ]}
      />

      <DataTable
        title="Daily Attendance Log"
        loading={loading}
        data={attendance}
        columns={[
          { key: "staff_code", header: "Emp Code" },
          { key: "staff_name", header: "Staff Member" },
          { key: "date", header: "Date" },
          { key: "hours_worked", header: "Hours Worked" },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
        ]}
      />
    </div>
  );
};
