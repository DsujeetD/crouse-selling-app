import { useState } from "react";
import { ArrowRight, Chrome, Eye, EyeOff } from "lucide-react";
import { Navigate, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { BrandMark } from "../components/BrandMark";
import { useAuth } from "../context/AuthContext";
import { api, getErrorMessage } from "../lib/api";

export default function LoginPage() {
  const localMode = process.env.REACT_APP_LOCAL_MODE === "true";
  const { user, setUser } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState("login");
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  if (user) return <Navigate to="/dashboard" replace />;

  const update = (event) => setForm({ ...form, [event.target.name]: event.target.value });
  const submit = async (event) => {
    event.preventDefault(); setBusy(true);
    try {
      const { data } = await api.post(`/auth/${mode}`, form);
      setUser(data); navigate("/dashboard"); toast.success(mode === "login" ? "Welcome back" : "Your workspace is ready");
    } catch (error) { toast.error(getErrorMessage(error)); } finally { setBusy(false); }
  };
  const googleLogin = () => {
    // REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    const redirectUrl = window.location.origin + "/dashboard";
    window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
  };

  return (
    <main className="auth-page" data-testid="login-page">
      <section className="auth-visual" data-testid="login-visual-panel">
        <img src="https://images.pexels.com/photos/13129482/pexels-photo-13129482.jpeg" alt="Geometric metallic architecture" data-testid="login-background-image" />
        <div className="auth-visual-overlay"><BrandMark /><div><p data-testid="login-visual-kicker">IDEA → INTERFACE</p><h1 data-testid="login-visual-heading">Software at<br />the speed of thought.</h1><span data-testid="login-visual-caption">Describe it. Shape it. Ship it.</span></div></div>
      </section>
      <section className="auth-form-panel" data-testid="login-form-panel">
        <div className="auth-form-wrap">
          <div className="mobile-brand"><BrandMark /></div>
          <p className="eyebrow" data-testid="login-form-eyebrow">YOUR BUILD SPACE</p>
          <h2 data-testid="login-form-heading">{mode === "login" ? "Welcome back" : "Create your account"}</h2>
          <p className="muted" data-testid="login-form-subtitle">Turn a plain-language idea into a working product.</p>
          {!localMode && <button className="google-button" onClick={googleLogin} data-testid="google-sign-in-button"><Chrome size={18} />Continue with Google</button>}
          {!localMode && <div className="auth-divider" data-testid="auth-divider"><span>OR USE EMAIL</span></div>}
          <form onSubmit={submit} data-testid="email-auth-form">
            {mode === "register" && <label data-testid="name-input-label">Name<input required name="name" value={form.name} onChange={update} placeholder="Your name" data-testid="name-input" /></label>}
            <label data-testid="email-input-label">Email<input required type="email" name="email" value={form.email} onChange={update} placeholder="you@company.com" data-testid="email-input" /></label>
            <label data-testid="password-input-label">Password<div className="password-field"><input required minLength={8} type={showPassword ? "text" : "password"} name="password" value={form.password} onChange={update} placeholder="At least 8 characters" data-testid="password-input" /><button type="button" onClick={() => setShowPassword(!showPassword)} aria-label="Toggle password visibility" data-testid="password-visibility-button">{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button></div></label>
            <button className="primary-button auth-submit" disabled={busy} data-testid="email-auth-submit-button">{busy ? "Working…" : mode === "login" ? "Sign in" : "Create account"}<ArrowRight size={17} /></button>
          </form>
          <button className="auth-mode" onClick={() => setMode(mode === "login" ? "register" : "login")} data-testid="auth-mode-toggle-button">{mode === "login" ? "New to Forge? Create an account" : "Already have an account? Sign in"}</button>
        </div>
      </section>
    </main>
  );
}