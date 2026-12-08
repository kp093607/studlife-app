import React, { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import {
  Award, BarChart3, Bell, BookOpen, Bot, Briefcase,
  Building2, Calendar, ChevronDown, ChevronLeft, ChevronRight,
  ClipboardCheck, Compass, FileSpreadsheet, FileText, FolderLock,
  GraduationCap, Layers, LayoutDashboard, LogOut, Menu, Moon,
  NotebookPen, Presentation, Search, Settings, ShieldCheck,
  Sparkles, Sun, Users, Wrench, X,
} from "lucide-react";

import { useDebounce } from "../hooks/useDebounce";
import { useI18n } from "../hooks/useI18n";
import apiClient from "../services/apiClient";
import { logoutUser } from "../store/authSlice";
import { setLanguage, setMobileDrawerOpen, toggleSidebar, toggleTheme } from "../store/uiSlice";

export default function AppShell({ children }) {
  const { user } = useSelector((state) => state.auth);
  const { theme, sidebarCollapsed, mobileDrawerOpen, reducedMotion } = useSelector((state) => state.ui);
  const { language, t } = useI18n();
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const location = useLocation();

  const [docStudioOpen, setDocStudioOpen] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const debouncedQuery = useDebounce(searchQuery, 300);
  const [searchResults, setSearchResults] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifOpen, setNotifOpen] = useState(false);

  useEffect(() => {
    let active = true;
    if (debouncedQuery.trim().length < 2) {
      setSearchResults([]);
      return undefined;
    }
    apiClient
      .get("/common/search/", { params: { q: debouncedQuery } })
      .then((res) => {
        if (active) setSearchResults(res.data.results || []);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [debouncedQuery]);

  const loadNotifications = () => {
    apiClient
      .get("/notifications/")
      .then((res) => {
        const items = res.data.results || res.data || [];
        setNotifications(items.slice(0, 8));
        setUnreadCount(items.filter((n) => !n.is_read).length);
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadNotifications();
  }, [location.pathname]);

  const navItems = [
    { to: "/dashboard", label: t("nav.dashboard"), icon: LayoutDashboard },
    { to: "/ai-assistant", label: t("nav.aiAssistant"), icon: Bot },
    { to: "/library", label: t("nav.library"), icon: BookOpen },
    { to: "/notes", label: t("nav.notes"), icon: NotebookPen },
    { to: "/flashcards", label: t("nav.flashcards"), icon: Layers },
    { to: "/quizzes", label: t("nav.quizzes"), icon: Sparkles },
    { to: "/exams", label: t("nav.exams"), icon: ClipboardCheck },
  ];

  const docItems = [
    { to: "/docstudio/word", label: t("nav.wordStudio"), icon: FileText },
    { to: "/docstudio/excel", label: t("nav.excelStudio"), icon: FileSpreadsheet },
    { to: "/docstudio/ppt", label: t("nav.pptStudio"), icon: Presentation },
    { to: "/docstudio/pdf", label: t("nav.pdfTools"), icon: Wrench },
  ];

  const workspaceItems = [
    { to: "/planner", label: t("nav.planner"), icon: Calendar },
    { to: "/groups", label: t("nav.groups"), icon: Users },
    { to: "/projects", label: t("nav.projects"), icon: Compass },
    { to: "/career", label: t("nav.career"), icon: Briefcase },
    { to: "/vault", label: t("nav.vault"), icon: FolderLock },
    { to: "/analytics", label: t("nav.analytics"), icon: BarChart3 },
  ];

  const roleItems = [];
  if (user && ["teacher", "institution_admin", "super_admin"].includes(user.role)) {
    roleItems.push({ to: "/teacher", label: t("nav.teacherPortal"), icon: GraduationCap });
  }
  if (user && ["institution_admin", "super_admin"].includes(user.role)) {
    roleItems.push({ to: "/institution", label: t("nav.institutionPortal"), icon: Building2 });
  }
  if (user && user.role === "super_admin") {
    roleItems.push({ to: "/admin", label: t("nav.adminPortal"), icon: ShieldCheck });
  }

  const breadcrumbs = location.pathname
    .split("/")
    .filter(Boolean)
    .map((seg) => seg.replace(/-/g, " "));

  const handleMarkAllRead = async () => {
    await apiClient.post("/notifications/mark_all_read/");
    loadNotifications();
  };

  const renderNavLinks = (isMobile = false) => (
    <nav className="flex-grow-1 pb-4" aria-label="Primary navigation">
      {navItems.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={() => isMobile && dispatch(setMobileDrawerOpen(false))}
            className={({ isActive }) => `sl-nav-item ${isActive ? "active" : ""}`}
            title={sidebarCollapsed && !isMobile ? item.label : undefined}
          >
            <Icon size={18} />
            {(!sidebarCollapsed || isMobile) && <span>{item.label}</span>}
          </NavLink>
        );
      })}

      {/* DOCSTUDIO group */}
      <button
        type="button"
        onClick={() => setDocStudioOpen((o) => !o)}
        className="sl-nav-item w-100 border-0 bg-transparent text-start justify-content-between"
      >
        <span className="d-flex align-items-center gap-2">
          <Award size={18} />
          {(!sidebarCollapsed || isMobile) && <span>{t("nav.docstudio")}</span>}
        </span>
        {(!sidebarCollapsed || isMobile) && (
          <ChevronDown size={15} style={{ transform: docStudioOpen ? "rotate(180deg)" : "none", transition: "transform 0.2s" }} />
        )}
      </button>
      {docStudioOpen &&
        docItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => isMobile && dispatch(setMobileDrawerOpen(false))}
              className={({ isActive }) => `sl-nav-item ${isActive ? "active" : ""}`}
              style={{ paddingLeft: sidebarCollapsed && !isMobile ? 14 : 30 }}
              title={sidebarCollapsed && !isMobile ? item.label : undefined}
            >
              <Icon size={16} />
              {(!sidebarCollapsed || isMobile) && <span>{item.label}</span>}
            </NavLink>
          );
        })}

      {workspaceItems.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={() => isMobile && dispatch(setMobileDrawerOpen(false))}
            className={({ isActive }) => `sl-nav-item ${isActive ? "active" : ""}`}
            title={sidebarCollapsed && !isMobile ? item.label : undefined}
          >
            <Icon size={18} />
            {(!sidebarCollapsed || isMobile) && <span>{item.label}</span>}
          </NavLink>
        );
      })}

      {roleItems.length > 0 && (
        <div className="mt-2 pt-2" style={{ borderTop: "1px solid rgba(255,255,255,0.1)" }}>
          {roleItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => isMobile && dispatch(setMobileDrawerOpen(false))}
                className={({ isActive }) => `sl-nav-item ${isActive ? "active" : ""}`}
              >
                <Icon size={18} />
                {(!sidebarCollapsed || isMobile) && <span>{item.label}</span>}
              </NavLink>
            );
          })}
        </div>
      )}

      <NavLink
        to="/settings"
        onClick={() => isMobile && dispatch(setMobileDrawerOpen(false))}
        className={({ isActive }) => `sl-nav-item mt-2 ${isActive ? "active" : ""}`}
      >
        <Settings size={18} />
        {(!sidebarCollapsed || isMobile) && <span>{t("nav.settings")}</span>}
      </NavLink>
    </nav>
  );

  return (
    <div className="sl-shell">
      {/* Desktop Sidebar */}
      <aside className={`sl-sidebar sl-sidebar-desktop ${sidebarCollapsed ? "collapsed" : ""}`}>
        <div className="d-flex align-items-center justify-content-between px-3 py-3">
          {!sidebarCollapsed && (
            <Link to="/dashboard" className="text-decoration-none d-flex align-items-center gap-2">
              <div
                className="d-flex align-items-center justify-content-center rounded"
                style={{ width: 32, height: 32, backgroundColor: "var(--sl-gold)", color: "#10233D", fontWeight: 800 }}
              >
                S
              </div>
              <div>
                <div style={{ color: "#fff", fontWeight: 700, fontSize: "1.05rem", lineHeight: 1.1 }}>STUDLIFE</div>
                <div style={{ color: "var(--sl-sidebar-muted)", fontSize: "0.68rem" }}>Academic Workspace</div>
              </div>
            </Link>
          )}
          <button
            type="button"
            className="btn btn-sm text-white border-0 ms-auto"
            aria-label="Toggle sidebar"
            onClick={() => dispatch(toggleSidebar())}
          >
            {sidebarCollapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
          </button>
        </div>
        {renderNavLinks(false)}
      </aside>

      {/* Mobile Drawer */}
      <AnimatePresence>
        {mobileDrawerOpen && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 0.45 }}
              exit={{ opacity: 0 }}
              onClick={() => dispatch(setMobileDrawerOpen(false))}
              style={{ position: "fixed", inset: 0, backgroundColor: "#000", zIndex: 1040 }}
            />
            <motion.aside
              initial={reducedMotion ? false : { x: -270 }}
              animate={{ x: 0 }}
              exit={{ x: -270 }}
              transition={{ duration: 0.2 }}
              className="sl-sidebar"
              style={{ position: "fixed", top: 0, bottom: 0, left: 0, zIndex: 1050 }}
            >
              <div className="d-flex align-items-center justify-content-between px-3 py-3">
                <span className="fw-bold text-white">STUDLIFE</span>
                <button
                  type="button"
                  className="btn btn-sm text-white border-0"
                  onClick={() => dispatch(setMobileDrawerOpen(false))}
                >
                  <X size={18} />
                </button>
              </div>
              {renderNavLinks(true)}
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      {/* Main Column */}
      <div className="sl-main">
        <header className="sl-topbar">
          <div className="d-flex align-items-center gap-2 flex-grow-1" style={{ maxWidth: 520 }}>
            <button
              type="button"
              className="btn btn-sm d-lg-none sl-btn-outline"
              aria-label="Open navigation menu"
              onClick={() => dispatch(setMobileDrawerOpen(true))}
            >
              <Menu size={18} />
            </button>

            <div className="position-relative flex-grow-1">
              <Search size={16} style={{ position: "absolute", left: 11, top: "50%", transform: "translateY(-50%)", color: "var(--sl-text-muted)" }} />
              <input
                type="search"
                className="form-control form-control-sm ps-5"
                placeholder={t("common.searchPlaceholder")}
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                aria-label="Global search"
              />
              {searchResults.length > 0 && (
                <div
                  className="sl-card p-2 position-absolute w-100 mt-1"
                  style={{ zIndex: 1060, maxHeight: 320, overflowY: "auto" }}
                >
                  {searchResults.map((item) => (
                    <button
                      key={`${item.type}-${item.id}`}
                      type="button"
                      className="btn btn-sm w-100 text-start d-flex justify-content-between align-items-center py-2 px-2 border-0"
                      style={{ color: "var(--sl-text)" }}
                      onClick={() => {
                        setSearchQuery("");
                        setSearchResults([]);
                        navigate(item.route);
                      }}
                    >
                      <span className="text-truncate">{item.title}</span>
                      <span className="sl-badge-teal text-capitalize ms-2">{item.type}</span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="d-flex align-items-center gap-2">
            {/* Quick Action */}
            <button
              type="button"
              className="sl-btn-primary d-none d-md-inline-flex align-items-center gap-1 py-1 px-2"
              onClick={() => navigate("/notes")}
            >
              <NotebookPen size={14} /> <span>New Note</span>
            </button>

            {/* Language Switch */}
            <button
              type="button"
              className="sl-btn-outline py-1 px-2"
              onClick={() => dispatch(setLanguage(language === "en" ? "ta" : "en"))}
              title="Switch Language (English / Tamil)"
            >
              {language === "en" ? "EN / தமிழ்" : "தமிழ் / EN"}
            </button>

            {/* Theme Switch */}
            <button
              type="button"
              className="sl-btn-outline py-1 px-2"
              aria-label="Toggle theme"
              onClick={() => dispatch(toggleTheme())}
            >
              {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
            </button>

            {/* Notifications */}
            <div className="position-relative">
              <button
                type="button"
                className="sl-btn-outline py-1 px-2 position-relative"
                aria-label="Notifications"
                onClick={() => setNotifOpen((o) => !o)}
              >
                <Bell size={16} />
                {unreadCount > 0 && (
                  <span
                    className="badge rounded-pill bg-danger"
                    style={{ position: "absolute", top: -5, right: -5, fontSize: "0.65rem" }}
                  >
                    {unreadCount}
                  </span>
                )}
              </button>
              {notifOpen && (
                <div
                  className="sl-card position-absolute end-0 mt-2 p-3"
                  style={{ width: 320, zIndex: 1060, maxHeight: 380, overflowY: "auto" }}
                >
                  <div className="d-flex justify-content-between align-items-center mb-2">
                    <strong>Notifications</strong>
                    <button type="button" className="btn btn-link btn-sm p-0" onClick={handleMarkAllRead}>
                      Mark all read
                    </button>
                  </div>
                  {notifications.length === 0 ? (
                    <p className="text-muted small mb-0">No notifications yet.</p>
                  ) : (
                    notifications.map((n) => (
                      <div
                        key={n.id}
                        className="py-2 border-bottom"
                        style={{ opacity: n.is_read ? 0.65 : 1, cursor: n.action_url ? "pointer" : "default" }}
                        onClick={() => {
                          if (n.action_url) {
                            setNotifOpen(false);
                            navigate(n.action_url);
                          }
                        }}
                      >
                        <div className="fw-semibold small">{n.title}</div>
                        <div className="text-muted" style={{ fontSize: "0.78rem" }}>{n.message}</div>
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>

            {/* Profile & Logout */}
            <div className="d-flex align-items-center gap-2 ps-2 border-start">
              <Link to="/settings" className="text-decoration-none d-none d-sm-block text-end" style={{ color: "var(--sl-text)" }}>
                <div className="fw-semibold" style={{ fontSize: "0.84rem", lineHeight: 1.1 }}>{user?.full_name}</div>
                <div className="text-muted text-capitalize" style={{ fontSize: "0.72rem" }}>{user?.role?.replace("_", " ")}</div>
              </Link>
              <button
                type="button"
                className="sl-btn-outline py-1 px-2"
                title={t("common.logout")}
                aria-label="Log out"
                onClick={() => dispatch(logoutUser())}
              >
                <LogOut size={16} />
              </button>
            </div>
          </div>
        </header>

        {/* Breadcrumb */}
        <div className="px-4 pt-3 d-flex align-items-center gap-2 small text-muted text-capitalize">
          <Link to="/dashboard" className="text-decoration-none" style={{ color: "var(--sl-teal)" }}>
            STUDLIFE
          </Link>
          {breadcrumbs.map((b, i) => (
            <React.Fragment key={i}>
              <span>/</span>
              <span>{b}</span>
            </React.Fragment>
          ))}
        </div>

        {/* Content */}
        <main className="sl-content">
          <motion.div
            key={location.pathname}
            initial={reducedMotion ? false : { opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.18 }}
          >
            {children}
          </motion.div>
        </main>
      </div>

      {/* Mobile Bottom Nav */}
      <nav className="sl-mobile-bottom-nav" aria-label="Mobile quick navigation">
        <NavLink to="/dashboard" className="text-decoration-none text-center small" style={{ color: "var(--sl-text)" }}>
          <LayoutDashboard size={18} className="d-block mx-auto" />
          <span style={{ fontSize: "0.7rem" }}>Home</span>
        </NavLink>
        <NavLink to="/notes" className="text-decoration-none text-center small" style={{ color: "var(--sl-text)" }}>
          <NotebookPen size={18} className="d-block mx-auto" />
          <span style={{ fontSize: "0.7rem" }}>Notes</span>
        </NavLink>
        <NavLink to="/quizzes" className="text-decoration-none text-center small" style={{ color: "var(--sl-text)" }}>
          <Sparkles size={18} className="d-block mx-auto" />
          <span style={{ fontSize: "0.7rem" }}>Quizzes</span>
        </NavLink>
        <NavLink to="/docstudio/word" className="text-decoration-none text-center small" style={{ color: "var(--sl-text)" }}>
          <FileText size={18} className="d-block mx-auto" />
          <span style={{ fontSize: "0.7rem" }}>Docs</span>
        </NavLink>
        <NavLink to="/planner" className="text-decoration-none text-center small" style={{ color: "var(--sl-text)" }}>
          <Calendar size={18} className="d-block mx-auto" />
          <span style={{ fontSize: "0.7rem" }}>Planner</span>
        </NavLink>
      </nav>
    </div>
  );
}
