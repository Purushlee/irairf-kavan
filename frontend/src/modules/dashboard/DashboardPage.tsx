
import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  Building2, Users, Cpu, ShieldAlert, AlertTriangle,
  Activity, CheckCircle, XCircle,
} from 'lucide-react';
import { dashboardService } from '@/services/platformService';
import { Skeleton } from '@/components/ui/skeleton';
import { Badge } from '@/components/ui/badge';

const SEVERITY_COLOR = {
  critical: 'text-red-400',
  high:     'text-orange-400',
  medium:   'text-yellow-400',
  low:      'text-emerald-400',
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
    initial={{ opacity: 0, scale: 0.97 }}
    animate={{ opacity: 1, scale: 1 }}
    className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 flex items-start gap-4 hover:border-slate-700 transition-colors"
  >
    <div className={`p-2.5 rounded-lg ${color}`}>{icon}</div>
    <div>
      {loading ? (
        <Skeleton className="h-7 w-16 mb-1" />
      ) : (
        <p className="text-2xl font-bold text-slate-100">{value}</p>
      )}
      <p className="text-sm text-slate-500">{label}</p>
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
    CRITICAL: 'text-red-400 bg-red-400/10 border-red-400/20',
    HIGH:     'text-orange-400 bg-orange-400/10 border-orange-400/20',
    MEDIUM:   'text-yellow-400 bg-yellow-400/10 border-yellow-400/20',
    CLEAR:    'text-emerald-400 bg-emerald-400/10 border-emerald-400/20',
  }[threatLevel];

  return (
    <div className="px-6 py-8 max-w-7xl mx-auto">
      {/* Header */}
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-slate-100">Platform Dashboard</h1>
            <p className="text-slate-500 text-sm mt-0.5">Real-time security & tenant overview</p>
          </div>
          <span className={`text-xs font-bold px-3 py-1.5 rounded-full border ${threatLevelColor}`}>
            Threat Level: {threatLevel}
          </span>
        </div>
      </motion.div>

      {/* Stat Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4 mb-8">
        <StatCard label="Total Tenants"    value={stats?.total_tenants ?? 0}      icon={<Building2 className="h-5 w-5" />}   color="bg-blue-500/10 text-blue-400"    loading={statsLoading} />
        <StatCard label="Active Users"     value={stats?.active_users ?? 0}       icon={<Users className="h-5 w-5" />}       color="bg-violet-500/10 text-violet-400" loading={statsLoading} />
        <StatCard label="Online Devices"   value={stats?.online_devices ?? 0}     icon={<Cpu className="h-5 w-5" />}         color="bg-cyan-500/10 text-cyan-400"     loading={statsLoading} />
        <StatCard label="Security Alerts"  value={stats?.security_alerts ?? 0}    icon={<ShieldAlert className="h-5 w-5" />} color="bg-orange-500/10 text-orange-400" loading={statsLoading} />
        <StatCard label="Critical Incidents" value={stats?.critical_incidents ?? 0} icon={<AlertTriangle className="h-5 w-5" />} color="bg-red-500/10 text-red-400" loading={statsLoading} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Threat Breakdown */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
          <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wide mb-4">Threat Breakdown</h2>
          {statsLoading ? (
            <div className="space-y-3">{[1,2,3,4].map(i => <Skeleton key={i} className="h-6 w-full" />)}</div>
          ) : (
            <div className="space-y-3">
              {Object.entries(stats?.threat_breakdown ?? { critical:0, high:0, medium:0, low:0 }).map(([level, count]) => {
                const pct = totalThreats > 0 ? Math.round((count / totalThreats) * 100) : 0;
                return (
                  <div key={level}>
                    <div className="flex justify-between text-xs mb-1">
                      <span className={`font-medium uppercase ${SEVERITY_COLOR[level as keyof typeof SEVERITY_COLOR]}`}>{level}</span>
                      <span className="text-slate-400">{count}</span>
                    </div>
                    <div className="h-1.5 rounded-full bg-slate-800">
                      <motion.div
                        initial={{ width: 0 }}
                        animate={{ width: `${pct}%` }}
                        transition={{ duration: 0.6, delay: 0.1 }}
                        className={`h-full rounded-full ${
                          level === 'critical' ? 'bg-red-500'
                          : level === 'high' ? 'bg-orange-500'
                          : level === 'medium' ? 'bg-yellow-500'
                          : 'bg-emerald-500'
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
        <div className="lg:col-span-2 rounded-xl border border-slate-800 bg-slate-900/60 p-5">
          <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wide mb-4 flex items-center gap-2">
            <Activity className="h-3.5 w-3.5" /> Recent Activity
          </h2>
          {activityLoading ? (
            <div className="space-y-3">{[1,2,3,4,5].map(i => <Skeleton key={i} className="h-10 w-full" />)}</div>
          ) : (
            <div className="space-y-2 overflow-y-auto max-h-64">
              {(activity ?? []).slice(0, 10).map((event) => (
                <motion.div
                  key={event.id}
                  initial={{ opacity: 0, x: 8 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="flex items-center gap-3 p-2.5 rounded-lg bg-slate-800/40 hover:bg-slate-800/70 transition-colors"
                >
                  {event.success
                    ? <CheckCircle className="h-3.5 w-3.5 text-emerald-400 flex-shrink-0" />
                    : <XCircle    className="h-3.5 w-3.5 text-red-400 flex-shrink-0" />
                  }
                  <span className="font-mono text-xs text-slate-300 flex-1">{event.event_type}</span>
                  <span className="text-xs text-slate-500 hidden sm:block">{event.user_email || '—'}</span>
                  <span className="text-xs text-slate-600">
                    {new Date(event.created_at).toLocaleTimeString()}
                  </span>
                </motion.div>
              ))}
              {!activity?.length && (
                <p className="text-center text-slate-600 text-sm py-8">No recent activity</p>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
