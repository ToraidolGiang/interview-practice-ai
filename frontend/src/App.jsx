import { Navigate, Route, Routes } from 'react-router'
import { GuestOnly, RequireAdmin, RequireAuth } from './auth/RequireAuth'
import AppLayout from './layouts/AppLayout'
import AdminLayout from './layouts/AdminLayout'
import AdminAccountPage from './pages/AdminAccountPage'
import AdminAuditLogPage from './pages/AdminAuditLogPage'
import AdminMonitoringPage from './pages/AdminMonitoringPage'
import AdminOperationsPage from './pages/AdminOperationsPage'
import AdminOverviewPage from './pages/AdminOverviewPage'
import AdminQuestionsPage from './pages/AdminQuestionsPage'
import AdminScoringConfigPage from './pages/AdminScoringConfigPage'
import AdminUsersPage from './pages/AdminUsersPage'
import DashboardPage from './pages/DashboardPage'
import ForgotPasswordPage from './pages/ForgotPasswordPage'
import HistoryPage from './pages/HistoryPage'
import LandingPage from './pages/LandingPage'
import LoginPage from './pages/LoginPage'
import NotFoundPage from './pages/NotFoundPage'
import PracticePage from './pages/PracticePage'
import ProfilePage from './pages/ProfilePage'
import QuestionsPage from './pages/QuestionsPage'
import RegisterPage from './pages/RegisterPage'
import ResetPasswordPage from './pages/ResetPasswordPage'
import ResultsPage from './pages/ResultsPage'
import SettingsPage from './pages/SettingsPage'
import UpgradePage from './pages/UpgradePage'
import UpgradeSuccessPage from './pages/UpgradeSuccessPage'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />

      <Route element={<GuestOnly />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      </Route>
      {/* Liên kết trong email đặt lại mật khẩu: mở được cả khi đang đăng nhập */}
      <Route path="/reset-password" element={<ResetPasswordPage />} />

      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/questions" element={<QuestionsPage />} />
          <Route path="/practice" element={<PracticePage />} />
          <Route path="/practice/:sessionId" element={<PracticePage />} />
          <Route path="/results/:sessionId" element={<ResultsPage />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/upgrade" element={<UpgradePage />} />
          <Route path="/upgrade/success" element={<UpgradeSuccessPage />} />
        </Route>
        {/* Khu quản trị có vỏ riêng (header QUẢN TRỊ), chỉ ADMIN vào được */}
        <Route element={<RequireAdmin />}>
          <Route element={<AdminLayout />}>
            <Route path="/admin" element={<AdminOverviewPage />} />
            <Route path="/admin/questions" element={<AdminQuestionsPage />} />
            <Route path="/admin/audit-logs" element={<AdminAuditLogPage />} />
            <Route path="/admin/scoring-config" element={<AdminScoringConfigPage />} />
            <Route path="/admin/account" element={<AdminAccountPage />} />
            <Route path="/admin/monitoring" element={<AdminMonitoringPage />} />
            <Route path="/admin/operations" element={<AdminOperationsPage />} />
            <Route path="/admin/users" element={<AdminUsersPage />} />
            {/* Đường dẫn cũ: thống kê nay nằm trong Tổng quan */}
            <Route path="/admin/analytics" element={<Navigate to="/admin" replace />} />
          </Route>
        </Route>
      </Route>

      <Route path="/home" element={<Navigate to="/" replace />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}
