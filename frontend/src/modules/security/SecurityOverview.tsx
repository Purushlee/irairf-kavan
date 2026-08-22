
import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { ShieldCheck, ShieldAlert, AlertTriangle, Info, Link as LinkIcon } from 'lucide-react';
import { securityService, dashboardService } from '@/services/platformService';
import { Skeleton } from '@/components/ui/skeleton';
import { Badge } from '@/components/ui/badge';
import { Link } from 'react-router-dom';

const SEV_ICON: Record<string, React.ReactNode> = {
  CRITICAL: <AlertTriangle className="h-4 w-4 text-red-400" />,
  HIGH:     <ShieldAlert className="h-4 w-4 text-orange-400" />,
  MEDIUM:   <ShieldAlert className="h-4 w-4 text-yellow-400" />,
  LOW:      <ShieldCheck className="h-4 w-4 text-emerald-400" />,
  INFO:     <Info className="h-4 w-4 text-blue-400" />,
};

const SEV_STYLE: Record<string, string> = {
  CRITICAL: 'border-red-500/30 bg-red-500/5',
  HIGH:     'border-orange-500/30 bg-orange-500/5',
  MEDIUM:   'border-yellow-500/30 bg-yellow-500/5',
  LOW:      'border-emerald-500/30 bg-emerald-500/5',
  INFO:     'border-blue-500/30 bg-blue-500/5',
};

export const SecurityOverview: React.FC = () => {
  const { data: stats, isLoading: statsLoading } = useQuery({ queryKey: ['dashboard-stats'], queryFn: dashboardService.getStats });
  const { data: events, isLoading: eventsLoading } = useQuery({ queryKey: ['security-events'], queryFn: () => securityService.listEvents({ resolved: 'false' }) });

  const threatLevel = stats
    ? stats.threat_breakdown.critical > 0 ? 'CRITICAL'
    : stats.threat_breakdown.high > 0 ? 'HIGH'
    : stats.threat_breakdown.medium > 0 ? 'MEDIUM'
    : 'CLEAR'
    : 'CLEAR';

  return (
    <div className="px-6 py-8 max-w-7xl mx-auto">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center gap-3 mb-6">
        <ShieldCheck className="h-6 w-6 text-emerald-400" />
        <div>
          <h1 className="text-xl font-bold text-slate-100">Security Overview</h1>
          <p className="text-slate-500 text-xs">Real-time threat monitoring and incident tracking</p>
        </div>
      </motion.div>

      {/* Threat level + breakdown */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-8">
        {['critical','high','medium','low'].map(level => (
          <div key={level} className={`rounded-xl border p-4 ${SEV_STYLE[level.toUpperCase()] ?? ''}`}>
            <div className="flex items-center gap-2 mb-1">
              {SEV_ICON[level.toUpperCase()]}
              <span className="text-xs font-semibold uppercase text-slate-400">{level}</span>
            </div>
            {statsLoading
              ? <Skeleton className="h-8 w-12" />
              : <p className="text-2xl font-bold text-slate-100">{stats?.threat_breakdown[level as keyof typeof stats.threat_breakdown] ?? 0}</p>
            }
          </div>
        ))}
        <div className="rounded-xl border border-slate-700 bg-slate-800/30 p-4 flex flex-col items-center justify-center gap-1">
          <p className="text-xs text-slate-500 uppercase">Total Alerts</p>
          {statsLoading
            ? <Skeleton className="h-8 w-12" />
            : <p className="text-2xl font-bold text-slate-100">{stats?.security_alerts ?? 0}</p>
          }
        </div>
      </div>

      {/* Recent unresolved events */}
      <div className="rounded-xl border border-slate-800 overflow-hidden">
        <div className="p-4 border-b border-slate-800 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-300">Unresolved Security Events</h2>
          <Link to="/security/incidents" className="text-xs text-primary hover:underline flex items-center gap-1">
            View Incidents <LinkIcon className="h-3 w-3" />
          </Link>
        </div>
        <div className="divide-y divide-slate-800">
          {eventsLoading && [1,2,3].map(i => <div key={i} className="p-4"><Skeleton className="h-10 w-full" /></div>)}
          {!eventsLoading && events?.slice(0, 8).map(event => (
            <motion.div key={event.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }}
              className="p-4 flex items-center gap-4 hover:bg-slate-800/30 transition-colors">
              {SEV_ICON[event.severity]}
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-slate-200 truncate">{event.event_type}</p>
                <p className="text-xs text-slate-500 truncate">{event.description}</p>
              </div>
              <div className="text-right flex-shrink-0">
                <p className="text-xs text-slate-500">{new Date(event.created_at).toLocaleString()}</p>
                {event.source_ip && <p className="text-xs font-mono text-slate-600">{event.source_ip}</p>}
              </div>
            </motion.div>
          ))}
          {!eventsLoading && !events?.length && (
            <div className="py-12 text-center text-slate-600">
              <ShieldCheck className="h-8 w-8 mx-auto mb-2 opacity-30" />All clear — no active threats
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
