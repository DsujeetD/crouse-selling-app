import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { BrandMark } from "./BrandMark";

export const ProtectedRoute = ({ children }) => {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <div className="route-loader" data-testid="auth-loading-state"><BrandMark /><span>Loading your workspace</span></div>;
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />;
  return children;
};