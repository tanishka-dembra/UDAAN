import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import ProtectedRoute from './components/auth/ProtectedRoute';
import AppShell from './components/layout/AppShell';
import { ROLES } from './config/navigation';
import { AuthProvider, useAuth } from './context/AuthContext';
import AdminDashboard from './pages/AdminDashboard';
import AssetsPage from './pages/AssetsPage';
import BeneficiariesPage from './pages/BeneficiariesPage';
import ClaimsPage from './pages/ClaimsPage';
import DonorDashboard from './pages/DonorDashboard';
import ImpactPage from './pages/ImpactPage';
import LoginPage from './pages/LoginPage';
import NgoDashboard from './pages/NgoDashboard';
import RegisterPage from './pages/RegisterPage';

function HomeRedirect() {
  const { user, loading, isAuthenticated } = useAuth();
  if (loading) return null;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <Navigate to={ROLES[user.role]?.defaultPath || '/login'} replace />;
}

function ProtectedLayout({ allowedRoles, children }) {
  return (
    <ProtectedRoute allowedRoles={allowedRoles}>
      <AppShell>{children}</AppShell>
    </ProtectedRoute>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/" element={<HomeRedirect />} />

          <Route
            path="/donor"
            element={
              <ProtectedLayout allowedRoles={['donor']}>
                <DonorDashboard />
              </ProtectedLayout>
            }
          />
          <Route
            path="/ngo"
            element={
              <ProtectedLayout allowedRoles={['ngo']}>
                <NgoDashboard />
              </ProtectedLayout>
            }
          />
          <Route
            path="/admin"
            element={
              <ProtectedLayout allowedRoles={['admin']}>
                <AdminDashboard />
              </ProtectedLayout>
            }
          />

          <Route
            path="/assets"
            element={
              <ProtectedLayout allowedRoles={['donor', 'ngo', 'admin']}>
                <AssetsPage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/beneficiaries"
            element={
              <ProtectedLayout allowedRoles={['ngo', 'admin']}>
                <BeneficiariesPage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/claims"
            element={
              <ProtectedLayout allowedRoles={['donor', 'ngo', 'admin']}>
                <ClaimsPage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/impact"
            element={
              <ProtectedLayout allowedRoles={['donor', 'ngo', 'admin']}>
                <ImpactPage />
              </ProtectedLayout>
            }
          />

          <Route path="*" element={<HomeRedirect />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
