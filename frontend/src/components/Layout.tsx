import React from "react";
import { NavLink } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  CalendarClock,
  GitBranch,
  History,
  LayoutDashboard,
  PlusCircle,
  Settings,
  TrainFront,
} from "lucide-react";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/new-request", label: "New Maintenance Request", icon: PlusCircle },
  { to: "/recommendations", label: "Recommendations", icon: CalendarClock },
  { to: "/schedules", label: "Train Schedule Explorer", icon: TrainFront },
  { to: "/tracks", label: "Track Information", icon: GitBranch },
  { to: "/history", label: "Maintenance History", icon: History },
  { to: "/settings", label: "Settings & Assumptions", icon: Settings },
];

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return (
    <div className="min-h-screen flex bg-[#090f1a] text-slate-100">
      <aside className="w-64 shrink-0 bg-[#0d1526] border-r border-[#22304a] flex flex-col">
        <div className="p-5 border-b border-[#22304a]">
          <div className="flex items-center gap-2.5 text-sky-400">
            <Activity className="w-6 h-6 shrink-0" />
            <div>
              <div className="text-sm font-bold tracking-wide uppercase text-slate-100">
                Prototype
              </div>
              <div className="text-[11px] text-slate-400 leading-tight">
                AI Block Planner · YNK
              </div>
            </div>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-sky-500/15 text-sky-300 border border-sky-500/30"
                    : "text-slate-300 hover:bg-[#162238] hover:text-white border border-transparent"
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-4 m-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-xs text-amber-200 space-y-1.5">
          <div className="flex items-center gap-1.5 font-semibold text-amber-300">
            <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
            <span>Decision-Support Only</span>
          </div>
          <p className="text-[11px] leading-relaxed text-amber-200/80">
            Demonstration prototype using synthetic/estimated data. Not an autonomous railway
            block authorization system. Final approval remains with authorized railway officials.
          </p>
        </div>
      </aside>

      <main className="flex-1 min-w-0 flex flex-col">
        <header className="h-14 border-b border-[#22304a] bg-[#0d1526]/80 backdrop-blur px-6 flex items-center justify-between">
          <div>
            <h1 className="text-sm font-semibold text-slate-100">
              AI-Powered Automatic Block Planning to Maximize Asset Availability
            </h1>
          </div>
          <div className="flex items-center gap-3 text-xs">
            <span className="px-2.5 py-1 rounded bg-slate-800 border border-slate-700 text-slate-300">
              Yelahanka (YNK) · Double-Line · Track A Focus
            </span>
            <span className="px-2.5 py-1 rounded bg-amber-500/15 border border-amber-500/40 text-amber-300 font-medium">
              PROTOTYPE / SYNTHETIC DATA
            </span>
          </div>
        </header>

        <div className="flex-1 p-6 overflow-y-auto">{children}</div>
      </main>
    </div>
  );
};
