import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  Building2, Users, Cpu, ShieldAlert, AlertTriangle,
  Activity, CheckCircle, XCircle,
} from 'lucide-react';
import { dashboardService } from '@/services/platformService';
import { Skeleton } from '@/components/ui/skeleton';

const SEVERITY_COLOR = {
  critical: 'text-red-400 font-bold',
  high:     'text-orange-400 font-bold',
  medium:   'text-yellow-400 font-bold',
  low:      'text-blue-400 font-bold',
};

interface StatCardProps {
  label: string;
  value: number | string;
  icon: React.ReactNode;
  color: string;
  loading?: boolean;
}

const StatCard: React.FC<StatCardProps> = ({ label, value, icon, color, loading }) => (
  <motion.div
    initial={{ opacity: 0, y: 4 }}
    animate={{ opacity: 1, y: 0 }}
    whileHover={{ y: -2 }}
    className="rounded-2xl border border-slate-900/60 bg-[#111821] shadow-neu-raised p-5 flex items-start gap-4 transition-all duration-200"
  >
    <div className={`p-2.5 rounded-xl bg-[#0B0F14] border border-slate-950/40 shadow-neu-inset ${color}`}>{icon}</div>
    <div>
      {loading ? (
        <Skeleton className="h-7 w-16 mb-1" />
      ) : (
        <p className="text-2xl font-black text-slate-100 tracking-tight leading-none mb-1">{value}</p>
      )}
      <p className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">{label}</p>
    </div>
  </motion.div>
);

export const DashboardPage: React.FC = () => {
  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: dashboardService.getStats,
    refetchInterval: 30000,
  });

  const { data: activity, isLoading: activityLoading } = useQuery({
    queryKey: ['dashboard-activity'],
    queryFn: dashboardService.getActivity,
    refetchInterval: 15000,
  });

  const totalThreats = stats
    ? Object.values(stats.threat_breakdown).reduce((a, b) => a + b, 0)
    : 0;

  const threatLevel = stats
    ? stats.threat_breakdown.critical > 0 ? 'CRITICAL'
    : stats.threat_breakdown.high > 0 ? 'HIGH'
    : stats.threat_breakdown.medium > 0 ? 'MEDIUM'
    : 'CLEAR'
    : 'CLEAR';

  const threatLevelColor = {
    CRITICAL: 'text-red-100 bg-red-600 border-red-700 shadow-[0_0_12px_rgba(239,68,68,0.4)]',
    HIGH:     'text-orange-100 bg-orange-600 border-orange-700 shadow-[0_0_12px_rgba(249,115,22,0.4)]',
    MEDIUM:   'text-yellow-900 bg-yellow-500 border-yellow-600 shadow-[0_0_12px_rgba(234,179,8,0.4)]',
    CLEAR:    'text-emerald-100 bg-emerald-600 border-emerald-700 shadow-[0_0_12px_rgba(16,185,129,0.4)]',
  }[threatLevel];

  return (
    <div className="space-y-6">
      {/* Header */}
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-slate-100 tracking-tight leading-none">Platform Dashboard</h1>
          <p className="text-slate-500 text-xs mt-1">Real-time security & multi-tenant operations console</p>
        </div>
        <span className={`text-[11px] font-extrabold px-3.5 py-1.5 rounded-full border tracking-wide uppercase select-none inline-block self-start ${threatLevelColor}`}>
          Threat Level: {threatLevel}
        </span>
      </motion.div>

      {/* Stat Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
        <StatCard label="Total Tenants"    value={stats?.total_tenants ?? 0}      icon={<Building2 className="h-4 w-4" />}   color="text-blue-400"    loading={statsLoading} />
        <StatCard label="Active Users"     value={stats?.active_users ?? 0}       icon={<Users className="h-4 w-4" />}       color="text-violet-400" loading={statsLoading} />
        <StatCard label="Online Devices"   value={stats?.online_devices ?? 0}     icon={<Cpu className="h-4 w-4" />}         color="text-cyan-400"     loading={statsLoading} />
        <StatCard label="Security Alerts"  value={stats?.security_alerts ?? 0}    icon={<ShieldAlert className="h-4 w-4" />} color="text-orange-400" loading={statsLoading} />
        <StatCard label="Critical Incidents" value={stats?.critical_incidents ?? 0} icon={<AlertTriangle className="h-4 w-4" />} color="text-red-400" loading={statsLoading} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Threat Breakdown */}
        <div className="rounded-2xl border border-slate-900/60 bg-[#111821] shadow-neu-raised p-5">
          <h2 className="text-xs font-semibold text-slate-400 uppercase tracking-widest mb-4">Threat Breakdown</h2>
          {statsLoading ? (
            <div className="space-y-3">{[1,2,3,4].map(i => <Skeleton key={i} className="h-6 w-full" />)}</div>
          ) : (
            <div className="space-y-4">
              {Object.entries(stats?.threat_breakdown ?? { critical:0, high:0, medium:0, low:0 }).map(([level, count]) => {
                const pct = totalThreats > 0 ? Math.round((count / totalThreats) * 100) : 0;
                return (
                  <div key={level} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className={`font-bold uppercase tracking-wider ${SEVERITY_COLOR[level as keyof typeof SEVERITY_COLOR]}`}>{level}</span>
                      <span className="text-slate-300 font-semibold">{count}</span>
                    </div>
                    <div className="h-2 rounded-full bg-[#0B0F14] border border-slate-950/40 p-0.5 shadow-neu-inset">
                      <motion.div
                        initial={{ width: 0 }}
                        animate={{ width: `${pct}%` }}
                        transition={{ duration: 0.6, delay: 0.1 }}
                        className={`h-full rounded-full ${
                          level === 'critical' ? 'bg-red-500 shadow-[0_0_8px_rgba(239,68,68,0.5)]'
                          : level === 'high' ? 'bg-orange-500 shadow-[0_0_8px_rgba(249,115,22,0.5)]'
                          : level === 'medium' ? 'bg-yellow-500 shadow-[0_0_8px_rgba(234,179,8,0.5)]'
                          : 'bg-blue-500 shadow-[0_0_8px_rgba(59,130,246,0.5)]'
                        }`}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Recent Activity */}
        <div className="lg:col-span-2 rounded-2xl border border-slate-900/60 bg-[#111821] shadow-neu-raised p-5">
          <h2 className="text-xs font-semibold text-slate-400 uppercase tracking-widest mb-4 flex items-center gap-2">
            <Activity className="h-3.5 w-3.5" /> Recent Activity Logs
          </h2>
          {activityLoading ? (
            <div className="space-y-3">{[1,2,3,4,5].map(i => <Skeleton key={i} className="h-10 w-full" />)}</div>
          ) : (
            <div className="space-y-2 overflow-y-auto max-h-64 pr-1">
              {(activity ?? []).slice(0, 10).map((event) => (
                <motion.div
                  key={event.id}
                  initial={{ opacity: 0, x: 8 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="flex items-center gap-3 p-2.5 rounded-xl bg-[#0B0F14] border border-slate-950/40 shadow-neu-inset hover:bg-[#111821]/50 transition-colors"
                >
                  {event.success
                    ? <CheckCircle className="h-4 w-4 text-emerald-500 flex-shrink-0" />
                    : <XCircle    className="h-4 w-4 text-red-500 flex-shrink-0" />
                  }
                  <span className="font-mono text-xs text-slate-200 flex-1 truncate">{event.event_type}</span>
                  <span className="text-[11px] text-slate-500 hidden sm:block truncate">{event.user_email || 'system-event'}</span>
                  <span className="text-[10px] text-slate-500 font-medium">
                    {new Date(event.created_at).toLocaleTimeString()}
                  </span>
                </motion.div>
              ))}
              {!activity?.length && (
                <p className="text-center text-slate-500 text-xs py-8">No recent activity logs recorded</p>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
