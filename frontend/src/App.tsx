import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { DashboardLayout } from "./layouts/DashboardLayout";
import { LoadingSpinner } from "./components/UI";
import { LoginPage } from "./pages/LoginPage";
import { DashboardPage } from "./pages/DashboardPage";
import { AIAssistantPage } from "./pages/AIAssistantPage";
import { KnowledgeBasePage } from "./pages/KnowledgeBasePage";
import { DocumentManagementPage } from "./pages/DocumentManagementPage";
import { SAPSettingsPage } from "./pages/SAPSettingsPage";
import { InventoryPage } from "./pages/InventoryPage";
import { ProductionAnalyticsPage } from "./pages/ProductionAnalyticsPage";
import { MaintenancePage } from "./pages/MaintenancePage";
import { AIAgentsPage } from "./pages/AIAgentsPage";
import { ReportsPage } from "./pages/ReportsPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { UserManagementPage } from "./pages/UserManagementPage";
import { AuditLogsPage } from "./pages/AuditLogsPage";
import { SystemSettingsPage } from "./pages/SystemSettingsPage";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <LoadingSpinner label="Verifying enterprise session..." />;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="assistant" element={<AIAssistantPage />} />
        <Route path="knowledge-base" element={<KnowledgeBasePage />} />
        <Route path="documents" element={<DocumentManagementPage />} />
        <Route path="sap-settings" element={<SAPSettingsPage />} />
        <Route path="inventory" element={<InventoryPage />} />
        <Route path="production" element={<ProductionAnalyticsPage />} />
        <Route path="maintenance" element={<MaintenancePage />} />
        <Route path="agents" element={<AIAgentsPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="notifications" element={<NotificationsPage />} />
        <Route path="users" element={<UserManagementPage />} />
        <Route path="audit-logs" element={<AuditLogsPage />} />
        <Route path="settings" element={<SystemSettingsPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}
