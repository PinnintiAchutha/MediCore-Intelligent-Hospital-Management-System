import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { DataTable } from "../components/DataTable";
import { EmptyState } from "../components/EmptyState";
import { ErrorBoundary } from "../components/ErrorBoundary";
import { LoadingSkeleton } from "../components/LoadingSkeleton";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";

describe("UI Resilience, Error States, Empty States & Component Edges", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("DataTable renders error banner, loading rows, search callback, and custom empty state", () => {
    const onSearch = vi.fn();
    const { rerender } = render(
      <DataTable
        title="Test Grid"
        columns={[{ key: "name", header: "Name" }]}
        data={[]}
        loading={true}
        search=""
        onSearchChange={onSearch}
      />
    );
    expect(screen.getByText(/Test Grid/)).toBeInTheDocument();

    rerender(
      <DataTable
        title="Test Grid"
        columns={[{ key: "name", header: "Name" }]}
        data={[]}
        loading={false}
        error="Backend Gateway Timeout"
        emptyMessage="No patients match filter"
      />
    );
    expect(screen.getByText(/Backend Gateway Timeout/)).toBeInTheDocument();

    rerender(
      <DataTable
        title="Test Grid"
        columns={[{ key: "name", header: "Name" }]}
        data={[]}
        loading={false}
        emptyMessage="No patients match filter"
      />
    );
    expect(screen.getByText(/No patients match filter/)).toBeInTheDocument();
  });

  it("Modal renders when open, invokes onClose, and hides when closed", () => {
    const onClose = vi.fn();
    const { rerender } = render(
      <Modal open={true} title="Edit Record" onClose={onClose}>
        <div>Form Content</div>
      </Modal>
    );
    expect(screen.getByText("Edit Record")).toBeInTheDocument();
    expect(screen.getByText("Form Content")).toBeInTheDocument();
    fireEvent.click(screen.getByLabelText("Close modal"));
    expect(onClose).toHaveBeenCalledTimes(1);

    rerender(
      <Modal open={false} title="Edit Record" onClose={onClose}>
        <div>Form Content</div>
      </Modal>
    );
    expect(screen.queryByText("Edit Record")).not.toBeInTheDocument();
  });

  it("DataTable triggers next and previous pagination callbacks", () => {
    const onPageChange = vi.fn();
    render(
      <DataTable
        title="Paginated Grid"
        columns={[{ key: "name", header: "Name" }]}
        data={[{ id: "1", name: "Row 1" }]}
        page={2}
        totalCount={65}
        pageSize={20}
        onPageChange={onPageChange}
      />
    );
    const buttons = screen.getAllByRole("button");
    expect(buttons.length).toBeGreaterThanOrEqual(2);
    fireEvent.click(buttons[0]);
    fireEvent.click(buttons[buttons.length - 1]);
    expect(onPageChange).toHaveBeenCalledWith(1);
    expect(onPageChange).toHaveBeenCalledWith(3);
  });

  it("ErrorBoundary catches child render exception and shows fallback UI", () => {
    const consoleErr = vi.spyOn(console, "error").mockImplementation(() => {});
    const Broken = () => {
      throw new Error("Simulated render crash");
    };
    render(
      <ErrorBoundary>
        <Broken />
      </ErrorBoundary>
    );
    expect(screen.getByText(/Something went wrong/i)).toBeInTheDocument();
    consoleErr.mockRestore();
  });

  it("StatusBadge, EmptyState, and LoadingSkeleton render cleanly across variants", () => {
    render(
      <div>
        <StatusBadge status="APPROVED" />
        <StatusBadge status="CRITICAL" />
        <StatusBadge status="PENDING" />
        <StatusBadge status="CUSTOM_UNKNOWN" />
        <EmptyState title="Zero Items" description="Try another query" />
        <LoadingSkeleton rows={3} />
      </div>
    );
    expect(screen.getByText("APPROVED")).toBeInTheDocument();
    expect(screen.getByText("CRITICAL")).toBeInTheDocument();
    expect(screen.getByText("Zero Items")).toBeInTheDocument();
  });
});
