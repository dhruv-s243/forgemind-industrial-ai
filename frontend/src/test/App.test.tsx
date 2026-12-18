import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../context/AuthContext";
import { AppRoutes } from "../App";
import { api } from "../services/apiClient";

vi.mock("recharts", () => ({
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  BarChart: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  Bar: () => <div />,
  CartesianGrid: () => <div />,
  XAxis: () => <div />,
  YAxis: () => <div />,
  Tooltip: () => <div />,
  Legend: () => <div />,
}));

describe("Industrial AI Frontend", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("validates login form and authenticates via API", async () => {
    const postSpy = vi.spyOn(api, "post").mockResolvedValueOnce({
      data: {
        access_token: "acc-123",
        refresh_token: "ref-123",
        token_type: "bearer",
        expires_in: 1800,
        user: {
          id: "u1",
          email: "admin@industrial-ai.io",
          username: "admin",
          full_name: "Platform Admin",
          role: "admin",
          permissions: ["analytics:read", "rag:query"],
          department: "Engineering",
          is_active: true,
          last_login_at: null,
          created_at: new Date().toISOString(),
        },
      },
    });
    vi.spyOn(api, "get").mockImplementation((url: string) => {
      if (url === "/analytics/overview") {
        return Promise.resolve({
          data: {
            kpis: {
              production_achievement_pct: 85.4,
              active_production_orders: 5,
              delayed_production_orders: 2,
              low_stock_materials: 2,
              open_maintenance_orders: 2,
              equipment_count: 5,
              indexed_documents: 3,
              total_ai_queries: 10,
            },
            is_simulated: true,
            data_source: "simulated",
          },
        });
      }
      return Promise.resolve({ data: { trends: [], stock_levels: [], summary: {} } });
    });

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={["/login"]}>
          <AppRoutes />
        </MemoryRouter>
      </AuthProvider>
    );

    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: /Sign In to Platform/i }));
    expect(screen.getByText(/Please enter your username\/email and password/i)).toBeInTheDocument();

    await user.type(screen.getByPlaceholderText("admin"), "admin");
    await user.type(screen.getByPlaceholderText("••••••••"), "ChangeMeAdmin123!");
    await user.click(screen.getByRole("button", { name: /Sign In to Platform/i }));

    await waitFor(() => {
      expect(postSpy).toHaveBeenCalledWith("/auth/login", {
        username_or_email: "admin",
        password: "ChangeMeAdmin123!",
      });
    });

    await waitFor(() => {
      expect(screen.getByText(/Executive Operations Dashboard/i)).toBeInTheDocument();
      expect(screen.getByText(/Simulated SAP Data/i)).toBeInTheDocument();
    });
  });

  it("renders AI Assistant page for authenticated user", async () => {
    localStorage.setItem("access_token", "acc-123");
    vi.spyOn(api, "get").mockImplementation((url: string) => {
      if (url === "/auth/me") {
        return Promise.resolve({
          data: {
            id: "u1",
            email: "eng@plant.io",
            username: "eng",
            full_name: "Lead Engineer",
            role: "engineer",
            permissions: ["rag:query"],
            department: "Reliability",
            is_active: true,
            last_login_at: null,
            created_at: new Date().toISOString(),
          },
        });
      }
      return Promise.resolve({ data: [] });
    });

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={["/assistant"]}>
          <AppRoutes />
        </MemoryRouter>
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText(/Enterprise AI Assistant/i)).toBeInTheDocument();
      expect(screen.getByText(/Why is production delayed\?/i)).toBeInTheDocument();
    });
  });
});
