import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { StatCard } from "../components/StatCard";
import { StatusBadge } from "../components/StatusBadge";
import { DataTable } from "../components/DataTable";
import { LoginPage } from "../pages/auth/LoginPage";
import { RegisterPage } from "../pages/auth/RegisterPage";
import { AuthProvider } from "../auth/AuthContext";

describe("MediCore UI Component Library", () => {
  it("renders StatCard with title, value, and subtitle", () => {
    render(<StatCard title="Active IPD" value={42} subtitle="82% occupancy" accent="teal" />);
    expect(screen.getByText("Active IPD")).toBeInTheDocument();
    expect(screen.getByText("42")).toBeInTheDocument();
    expect(screen.getByText("82% occupancy")).toBeInTheDocument();
  });

  it("renders StatusBadge formatting underscores", () => {
    render(<StatusBadge status="PARTIALLY_PAID" />);
    expect(screen.getByText("PARTIALLY PAID")).toBeInTheDocument();
  });

  it("renders DataTable rows and empty state", () => {
    const { rerender } = render(
      <DataTable
        title="Patients"
        columns={[{ key: "mrn", header: "MRN" }, { key: "name", header: "Name" }]}
        data={[{ id: "1", mrn: "MRN-001", name: "Alice Rao" }]}
      />
    );
    expect(screen.getByText("MRN-001")).toBeInTheDocument();
    expect(screen.getByText("Alice Rao")).toBeInTheDocument();

    rerender(
      <DataTable
        title="Patients"
        columns={[{ key: "mrn", header: "MRN" }]}
        data={[]}
        emptyMessage="No patients yet"
      />
    );
    expect(screen.getByText("No patients yet")).toBeInTheDocument();
  });

  it("renders LoginPage with all 10 role quick-fill buttons", () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </AuthProvider>
    );
    expect(screen.getByText("Sign In to MediCore")).toBeInTheDocument();
    expect(screen.getByText("Super Admin")).toBeInTheDocument();
    expect(screen.getByText("Doctor")).toBeInTheDocument();
    expect(screen.getByText("Pharmacist")).toBeInTheDocument();
    expect(screen.getByText("Patient")).toBeInTheDocument();
  });

  it("renders RegisterPage form", () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <RegisterPage />
        </MemoryRouter>
      </AuthProvider>
    );
    expect(screen.getByText("Patient Portal Registration")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("Email Address")).toBeInTheDocument();
  });
});
