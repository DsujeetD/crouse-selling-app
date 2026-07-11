import { useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { BrandMark } from "../components/BrandMark";
import { useAuth } from "../context/AuthContext";
import { api, getErrorMessage } from "../lib/api";

export default function AuthCallback() {
  const processed = useRef(false);
  const navigate = useNavigate();
  const { setUser } = useAuth();
  useEffect(() => {
    if (processed.current) return;
    processed.current = true;
    const sessionId = new URLSearchParams(window.location.hash.slice(1)).get("session_id");
    if (!sessionId) { navigate("/login", { replace: true }); return; }
    api.post("/auth/google/session", { session_id: sessionId }).then(({ data }) => {
      setUser(data); window.history.replaceState(null, "", "/dashboard"); navigate("/dashboard", { replace: true });
    }).catch((error) => { toast.error(getErrorMessage(error)); navigate("/login", { replace: true }); });
  }, [navigate, setUser]);
  return <div className="route-loader" data-testid="google-auth-callback-state"><BrandMark /><span>Securing your workspace</span></div>;
}