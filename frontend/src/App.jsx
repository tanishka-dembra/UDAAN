import { useEffect, useState } from 'react';
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useNavigate,
} from 'react-router-dom';
import AppShell from './components/layout/AppShell';
import { ROLES } from './config/navigation';
import AdminDashboard from './pages/AdminDashboard';
import AssetsPage from './pages/AssetsPage';
import BeneficiariesPage from './pages/BeneficiariesPage';
import ClaimsPage from './pages/ClaimsPage';
import DonorDashboard from './pages/DonorDashboard';
import ImpactPage from './pages/ImpactPage';
import NgoDashboard from './pages/NgoDashboard';
import { udaanApi } from './services/api';

function UdaanRouter() {
  const [activeRole, setActiveRole] = useState('admin');
  const [health, setHealth] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    let active = true;
    udaanApi
      .getHealth()
      .then((res) => {
        if (active) setHealth(res);
      })
      .catch(() => {
        if (active) setHealth({ status: 'offline' });
      });
    return () => {
      active = false;
    };
  }, []);

  const handleRoleChange = (nextRole) => {
    setActiveRole(nextRole);
    navigate(ROLES[nextRole]?.defaultPath || '/admin');
  };

  return (
    <AppShell
      activeRole={activeRole}
      onRoleChange={handleRoleChange}
      health={health}
    >
      <Routes>
        <Route path="/" element={<Navigate to="/admin" replace />} />
        <Route path="/donor" element={<DonorDashboard />} />
        <Route path="/ngo" element={<NgoDashboard />} />
        <Route path="/admin" element={<AdminDashboard />} />
        <Route path="/assets" element={<AssetsPage activeRole={activeRole} />} />
        <Route
          path="/beneficiaries"
          element={<BeneficiariesPage activeRole={activeRole} />}
        />
        <Route path="/claims" element={<ClaimsPage activeRole={activeRole} />} />
        <Route path="/impact" element={<ImpactPage />} />
        <Route
          path="*"
          element={<Navigate to={ROLES[activeRole]?.defaultPath || '/admin'} replace />}
        />
      </Routes>
    </AppShell>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <UdaanRouter />
    </BrowserRouter>
  );
}

