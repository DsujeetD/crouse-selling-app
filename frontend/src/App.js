import "@/App.css";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { Toaster } from "sonner";
import { AuthProvider } from "./context/AuthContext";
import { ProtectedRoute } from "./components/ProtectedRoute";
import AuthCallback from "./pages/AuthCallback";
import BuilderPage from "./pages/BuilderPage";
import DashboardPage from "./pages/DashboardPage";
import LoginPage from "./pages/LoginPage";
import PublicProjectPage from "./pages/PublicProjectPage";

const AppRoutes = () => {
  const location = useLocation();
  if (location.hash?.includes("session_id=")) return <AuthCallback />;
  return <Routes>
    <Route path="/login" element={<LoginPage />} />
    <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
    <Route path="/builder/:projectId" element={<ProtectedRoute><BuilderPage /></ProtectedRoute>} />
    <Route path="/p/:slug" element={<PublicProjectPage />} />
    <Route path="*" element={<Navigate to="/dashboard" replace />} />
  </Routes>;
};

function App() {
  return (
    <BrowserRouter>
      <AuthProvider><AppRoutes /><Toaster theme="dark" richColors position="top-center" /></AuthProvider>
    </BrowserRouter>
  );
}

export default App;
