import { Blocks, FolderKanban, LogOut, Plus, Settings } from "lucide-react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { BrandMark } from "./BrandMark";

export const AppSidebar = ({ onNew }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const signOut = async () => { await logout(); navigate("/login"); };
  return (
    <aside className="app-sidebar" data-testid="dashboard-sidebar">
      <BrandMark />
      <button className="sidebar-new" onClick={onNew} data-testid="sidebar-new-project-button"><Plus size={17} />New build</button>
      <nav data-testid="dashboard-navigation">
        <NavLink to="/dashboard" data-testid="nav-projects-link"><FolderKanban size={17} />Projects</NavLink>
        <a href="#prompt-library" data-testid="nav-inspiration-link"><Blocks size={17} />Inspiration</a>
        <button disabled data-testid="nav-settings-button"><Settings size={17} />Settings</button>
      </nav>
      <div className="sidebar-user" data-testid="sidebar-user-profile">
        {user?.picture ? <img src={user.picture} alt="" data-testid="sidebar-user-avatar" /> : <span data-testid="sidebar-user-initial">{user?.name?.[0]}</span>}
        <div><strong data-testid="sidebar-user-name">{user?.name}</strong><small data-testid="sidebar-user-email">{user?.email}</small></div>
        <button aria-label="Sign out" onClick={signOut} data-testid="sidebar-sign-out-button"><LogOut size={16} /></button>
      </div>
    </aside>
  );
};