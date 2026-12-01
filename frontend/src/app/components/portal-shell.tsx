"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  ArrowLeftRight,
  Bell,
  BookOpen,
  Building2,
  CalendarDays,
  ClipboardCheck,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Search,
  Settings,
  Users,
  type LucideIcon,
} from "lucide-react";

type PortalRole = "admin" | "teacher";

type NavigationItem = {
  href: string;
  label: string;
  icon: LucideIcon;
};

const navigation: Record<PortalRole, NavigationItem[]> = {
  admin: [
    { href: "/admin", label: "Vue d'ensemble", icon: LayoutDashboard },
    { href: "/admin/users", label: "Utilisateurs", icon: Users },
    { href: "/admin/formations", label: "Formations", icon: BookOpen },
    { href: "/admin/departments", label: "Départements", icon: Building2 },
    { href: "/admin/admissions", label: "Préinscriptions", icon: ClipboardCheck },
    { href: "/admin/settings", label: "Paramètres", icon: Settings },
  ],
  teacher: [
    { href: "/teacher", label: "Tableau de bord", icon: LayoutDashboard },
    { href: "/teacher/courses", label: "Matières des programmes", icon: BookOpen },
    { href: "/teacher/students", label: "Candidats", icon: Users },
    { href: "/teacher/schedule", label: "Emploi du temps", icon: CalendarDays },
    { href: "/teacher/grades", label: "Notes et évaluations", icon: ClipboardCheck },
    { href: "/teacher/settings", label: "Paramètres", icon: Settings },
  ],
};

const profiles: Record<PortalRole, { name: string; role: string; initials: string }> = {
  admin: { name: "Administration", role: "Espace administratif", initials: "AD" },
  teacher: { name: "Enseignant", role: "Aucune session connectée", initials: "EN" },
};

export default function PortalShell({
  role,
  children,
}: Readonly<{ role: PortalRole; children: React.ReactNode }>) {
  const pathname = usePathname();
  const router = useRouter();
  const profile = profiles[role];
  const otherSpace = role === "admin" ? "/teacher" : "/admin";
  const otherSpaceLabel = role === "admin" ? "Espace enseignant" : "Espace administration";

  function logout() {
    window.sessionStorage.removeItem("smartcampus_access_token");
    router.replace("/login");
  }

  return (
    <main className="portal-shell portal-layout">
      <aside className="sidebar">
        <Link className="sidebar-brand" href="/">
          <span className="brand-mark"><GraduationCap size={21} /></span>
          <strong>SmartCampus <span>AI</span></strong>
        </Link>
        <nav className="sidebar-nav" aria-label={role === "admin" ? "Administration" : "Espace enseignant"}>
          {navigation[role].map(({ href, label, icon: Icon }) => {
            const active = pathname === href;
            return (
              <Link
                className={active ? "active" : ""}
                href={href}
                key={href}
                aria-current={active ? "page" : undefined}
              >
                <Icon size={17} />
                <span>{label}</span>
              </Link>
            );
          })}
        </nav>
        <div className="sidebar-profile">
          <div className="avatar">{profile.initials}</div>
          <div><strong>{profile.name}</strong><small>{profile.role}</small></div>
        </div>
      </aside>
      <section className="portal-main">
        <header className="portal-topbar">
          <h2>{role === "admin" ? "Administration" : "Espace enseignant"}</h2>
          <div className="topbar-actions">
            <button type="button" aria-label="Rechercher"><Search size={16} /></button>
            <button type="button" aria-label="Notifications"><Bell size={16} /></button>
            <Link href={otherSpace} aria-label={otherSpaceLabel} title={otherSpaceLabel}>
              <ArrowLeftRight size={16} />
            </Link>
            <button type="button" onClick={logout} aria-label="Se déconnecter" title="Se déconnecter">
              <LogOut size={16} />
            </button>
          </div>
        </header>
        {children}
      </section>
    </main>
  );
}
