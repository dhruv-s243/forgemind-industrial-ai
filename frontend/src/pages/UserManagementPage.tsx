import { useEffect, useState } from "react";
import { api, extractErrorMessage } from "../services/apiClient";
import { useAuth } from "../context/AuthContext";
import type { PaginatedResponse, User } from "../types/api";
import { ErrorBanner, LoadingSpinner, PageHeader, StatusPill } from "../components/UI";

export function UserManagementPage() {
  const { hasPermission } = useAuth();
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<PaginatedResponse<User>>("/users");
      setUsers(res.data.items);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const changeRole = async (id: string, role_name: string) => {
    try {
      await api.patch(`/users/${id}/role`, { role_name });
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const toggleStatus = async (id: string, is_active: boolean) => {
    try {
      await api.patch(`/users/${id}/status`, { is_active });
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="User Management & RBAC"
        subtitle="Manage enterprise user accounts, roles (Admin, Manager, Engineer, Viewer), and activation."
      />
      {error && <ErrorBanner message={error} />}
      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-navy-700 bg-navy-900">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-navy-700 bg-navy-950/60 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Department</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-3">
                    <div className="font-medium text-white">{u.full_name}</div>
                    <div className="text-xs text-slate-400">
                      {u.username} • {u.email}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-slate-300">{u.department}</td>
                  <td className="px-4 py-3">
                    <select
                      disabled={!hasPermission("users:write")}
                      value={u.role}
                      onChange={(e) => void changeRole(u.id, e.target.value)}
                      className="rounded border border-navy-600 bg-navy-950 px-2.5 py-1 text-xs uppercase text-white"
                    >
                      <option value="admin">Admin</option>
                      <option value="manager">Manager</option>
                      <option value="engineer">Engineer</option>
                      <option value="viewer">Viewer</option>
                    </select>
                  </td>
                  <td className="px-4 py-3">
                    <StatusPill status={u.is_active ? "ACTIVE" : "DISABLED"} />
                  </td>
                  <td className="px-4 py-3">
                    {hasPermission("users:write") && (
                      <button
                        onClick={() => void toggleStatus(u.id, !u.is_active)}
                        className="rounded border border-navy-600 bg-navy-800 px-3 py-1 text-xs text-slate-200 hover:bg-navy-700"
                      >
                        {u.is_active ? "Disable" : "Activate"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
