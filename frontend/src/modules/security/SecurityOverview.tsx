import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { ShieldCheck, ShieldAlert, AlertTriangle, Info, Link as LinkIcon } from 'lucide-react';
import { securityService, dashboardService } from '@/services/platformService';
import { Skeleton } from '@/components/ui/skeleton';
import { Link } from 'react-router-dom';

const SEV_ICON: Record<string, React.ReactNode> = {
  CRITICAL: <AlertTriangle className="h-4 w-4 text-red-500" />,
  HIGH:     <ShieldAlert className="h-4 w-4 text-orange-500" />,
  MEDIUM:   <ShieldAlert className="h-4 w-4 text-yellow-500" />,
  LOW:      <ShieldCheck className="h-4 w-4 text-blue-500" />,
  INFO:     <Info className="h-4 w-4 text-slate-400" />,
};

const SEV_STYLE: Record<string, string> = {
  CRITICAL: 'border-red-550/20 bg-[#111821] text-red-400',
  HIGH:     'border-orange-550/20 bg-[#111821] text-orange-400',
  MEDIUM:   'border-yellow-550/20 bg-[#111821] text-yellow-400',
  LOW:      'border-blue-550/20 bg-[#111821] text-blue-400',
  INFO:     'border-slate-800/40 bg-[#111821] text-slate-400',
};

export const SecurityOverview: React.FC = () => {
  const { data: stats, isLoading: statsLoading } = useQuery({ queryKey: ['dashboard-stats'], queryFn: dashboardService.getStats });
  const { data: events, isLoading: eventsLoading } = useQuery({ queryKey: ['security-events'], queryFn: () => securityService.listEvents({ resolved: 'false' }) });

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center gap-3">
        <ShieldCheck className="h-6 w-6 text-amber-500" />
        <div>
          <h1 className="text-2xl font-black text-slate-100 tracking-tight leading-none">Security Overview</h1>
          <p className="text-slate-500 text-xs mt-1">Real-time threat monitoring and incident tracking</p>
        </div>
      </motion.div>

      {/* Threat level + breakdown */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        {['critical','high','medium','low'].map(level => (
          <div key={level} className={`rounded-2xl border border-slate-900/60 shadow-neu-raised p-4 transition-all duration-200 hover:translate-y-[-1px] ${SEV_STYLE[level.toUpperCase()] ?? ''}`}>
            <div className="flex items-center gap-2 mb-2">
              {SEV_ICON[level.toUpperCase()]}
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">{level}</span>
            </div>
            {statsLoading
              ? <Skeleton className="h-8 w-12" />
              : <p className="text-2xl font-black tracking-tight leading-none text-slate-100">{stats?.threat_breakdown[level as keyof typeof stats.threat_breakdown] ?? 0}</p>
            }
          </div>
        ))}
        <div className="rounded-2xl border border-slate-900/60 bg-[#111821] shadow-neu-raised p-4 flex flex-col items-center justify-center gap-1">
          <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Total Alerts</p>
          {statsLoading
            ? <Skeleton className="h-8 w-12" />
            : <p className="text-2xl font-black tracking-tight leading-none text-slate-100">{stats?.security_alerts ?? 0}</p>
          }
        </div>
      </div>

      {/* Recent unresolved events */}
      <div className="rounded-2xl border border-slate-900/60 bg-[#111821] shadow-neu-raised overflow-hidden">
        <div className="p-4 border-b border-slate-900/40 flex items-center justify-between">
          <h2 className="text-xs font-semibold text-slate-400 uppercase tracking-widest">Unresolved Security Events</h2>
          <Link to="/security/incidents" className="text-xs text-amber-500 hover:text-amber-600 font-semibold flex items-center gap-1 transition-colors">
            View Incidents <LinkIcon className="h-3 w-3" />
          </Link>
        </div>
        <div className="divide-y divide-slate-900/40 bg-[#0B0F14]/20">
          {eventsLoading && [1,2,3].map(i => <div key={i} className="p-4"><Skeleton className="h-10 w-full" /></div>)}
          {!eventsLoading && events?.slice(0, 8).map(event => (
            <motion.div key={event.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }}
              className="p-4 flex items-center gap-4 hover:bg-[#0B0F14]/40 transition-colors">
              <div className="h-8 w-8 rounded-xl bg-[#0B0F14] border border-slate-950/40 shadow-neu-inset flex items-center justify-center">
                {SEV_ICON[event.severity]}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-bold text-slate-200 truncate">{event.event_type}</p>
                <p className="text-xs text-slate-500 truncate mt-0.5">{event.description}</p>
              </div>
              <div className="text-right flex-shrink-0">
                <p className="text-xs text-slate-400 font-semibold">{new Date(event.created_at).toLocaleString()}</p>
                {event.source_ip && <p className="text-[10px] font-mono text-slate-600 mt-0.5">{event.source_ip}</p>}
              </div>
            </motion.div>
          ))}
          {!eventsLoading && !events?.length && (
            <div className="py-12 text-center text-slate-500 text-sm">
              <ShieldCheck className="h-8 w-8 mx-auto mb-2 opacity-30 text-amber-500 animate-pulse" />
              All clear — no active security events detected
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
