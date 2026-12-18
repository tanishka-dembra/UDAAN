import { Navigate, useLocation } from 'react-router-dom';
import { LoadingState } from '../ui/EmptyState';
import { ROLES } from '../../config/navigation';
import { useAuth } from '../../context/AuthContext';

export default function ProtectedRoute({ allowedRoles, children }) {
  const { user, loading, isAuthenticated } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="mx-auto max-w-md py-20">
        <LoadingState label="Verifying your UDAAN session..." />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    const fallback = ROLES[user.role]?.defaultPath || '/';
    return <Navigate to={fallback} replace />;
  }

  return children;
}

