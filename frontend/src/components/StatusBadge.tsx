import React from "react";

interface BadgeProps {
  label: string;
  tone?: "green" | "red" | "amber" | "blue" | "slate";
}

const TONE_MAP: Record<NonNullable<BadgeProps["tone"]>, string> = {
  green: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40",
  red: "bg-rose-500/15 text-rose-300 border-rose-500/40",
  amber: "bg-amber-500/15 text-amber-300 border-amber-500/40",
  blue: "bg-sky-500/15 text-sky-300 border-sky-500/40",
  slate: "bg-slate-700/50 text-slate-300 border-slate-600/60",
};

export const StatusBadge: React.FC<BadgeProps> = ({ label, tone = "slate" }) => (
  <span
    className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${TONE_MAP[tone]}`}
  >
    {label}
  </span>
);

export function provenanceTone(classification: string): NonNullable<BadgeProps["tone"]> {
  switch (classification) {
    case "VERIFIED_OFFICIAL":
      return "green";
    case "PUBLIC_REFERENCE":
      return "blue";
    case "SIMULATED":
    case "ESTIMATED":
      return "amber";
    case "UNVERIFIED":
      return "red";
    default:
      return "slate";
  }
}

export function requestStatusTone(status: string): NonNullable<BadgeProps["tone"]> {
  switch (status) {
    case "APPROVED":
    case "FEASIBLE":
    case "RECOMMENDED":
      return "green";
    case "INFEASIBLE":
      return "red";
    case "PENDING":
      return "amber";
    default:
      return "slate";
  }
}
