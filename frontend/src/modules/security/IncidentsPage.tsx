import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { ShieldAlert, CheckCircle, ShieldOff } from 'lucide-react';
import { securityService } from '@/services/platformService';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { toast } from 'sonner';
import { IncidentDetailModal } from './IncidentDetailModal';

const SEV_STYLE: Record<string, string> = {
  CRITICAL: 'text-red-400 border-red-500/40 bg-red-500/10',
  HIGH:     'text-orange-400 border-orange-500/40 bg-orange-500/10',
  MEDIUM:   'text-yellow-400 border-yellow-500/40 bg-yellow-500/10',
  LOW:      'text-blue-400 border-blue-500/40 bg-blue-500/10',
};

const STATUS_STYLE: Record<string, string> = {
  OPEN:        'text-red-400 bg-red-400/10',
  IN_PROGRESS: 'text-orange-400 bg-orange-400/10',
  RESOLVED:    'text-emerald-400 bg-emerald-400/10',
  CLOSED:      'text-slate-400 bg-slate-400/10',
};

export const IncidentsPage: React.FC = () => {
  const qc = useQueryClient();
  const { data: incidents, isLoading } = useQuery({
    queryKey: ['incidents'],
    queryFn: () => securityService.listIncidents(),
  });

  const [modalOpen, setModalOpen] = useState(false);
  const [selectedIncidentId, setSelectedIncidentId] = useState<string | null>(null);

  const resolveMutation = useMutation({
    mutationFn: securityService.resolveIncident,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['incidents'] });
      toast.success('Incident resolved');
    },
  });

  const hasIncidents = !isLoading && !!incidents?.length;
  const isEmpty = !isLoading && !incidents?.length;

  return (
    <div className="space-y-5">
      {/* Page Header */}
      <motion.div
        initial={{ opacity: 0, y: -8 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-center gap-3"
      >
        <ShieldAlert className="h-6 w-6 text-amber-500 flex-shrink-0" />
        <div>
          <h1 className="text-2xl font-black text-slate-100 tracking-tight leading-none">
            Incidents
          </h1>
          <p className="text-slate-500 text-xs mt-1">
            Track and respond to active security incidents
          </p>
        </div>
      </motion.div>

      {/* Table card */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="rounded-2xl border border-slate-900/60 bg-[#111821] shadow-neu-raised overflow-hidden"
      >
        {/* Loading skeletons */}
        {isLoading && (
          <div className="p-4 space-y-3">
            {[1, 2, 3].map(i => (
              <Skeleton key={i} className="h-10 w-full rounded-xl" />
            ))}
          </div>
        )}

        {/* Empty state — no table header shown */}
        {isEmpty && (
          <div className="flex flex-col items-center justify-center py-16 px-6 text-center gap-4">
            <div className="h-14 w-14 rounded-2xl bg-[#0B0F14] border border-slate-900/60 shadow-neu-inset flex items-center justify-center">
              <ShieldOff className="h-7 w-7 text-slate-500" />
            </div>
            <div>
              <p className="text-sm font-bold text-slate-300">
                No security incidents found
              </p>
              <p className="text-xs text-slate-500 mt-1 max-w-xs">
                There are currently no active incidents for your scope.
              </p>
            </div>
          </div>
        )}

        {/* Populated table */}
        {hasIncidents && (
          <Table>
            <TableHeader>
              <TableRow className="border-slate-900/60 hover:bg-transparent">
                <TableHead className="text-slate-400 text-xs font-semibold uppercase tracking-wider py-3 pl-5">Title</TableHead>
                <TableHead className="text-slate-400 text-xs font-semibold uppercase tracking-wider">Severity</TableHead>
                <TableHead className="text-slate-400 text-xs font-semibold uppercase tracking-wider">Status</TableHead>
                <TableHead className="text-slate-400 text-xs font-semibold uppercase tracking-wider">Created</TableHead>
                <TableHead className="text-slate-400 text-xs font-semibold uppercase tracking-wider text-right pr-5">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {incidents?.map(inc => (
                <TableRow key={inc.id} className="border-slate-900/40 hover:bg-[#0B0F14]/40">
                  <TableCell className="font-medium text-slate-200 pl-5 py-3">{inc.title}</TableCell>
                  <TableCell>
                    <span className={`text-[11px] font-bold px-2 py-0.5 rounded-md border ${SEV_STYLE[inc.severity] ?? 'text-slate-400 border-slate-700 bg-slate-700/20'}`}>
                      {inc.severity}
                    </span>
                  </TableCell>
                  <TableCell>
                    <span className={`text-[11px] font-semibold px-2 py-0.5 rounded-md ${STATUS_STYLE[inc.status] ?? 'text-slate-400 bg-slate-400/10'}`}>
                      {inc.status.replace('_', ' ')}
                    </span>
                  </TableCell>
                  <TableCell className="text-slate-500 text-xs">
                    {new Date(inc.created_at).toLocaleDateString()}
                  </TableCell>
                  <TableCell className="text-right pr-5">
                    <div className="flex items-center justify-end gap-1">
                      <Button
                        variant="ghost"
                        size="sm"
                        className="text-slate-400 hover:text-blue-400 h-7 text-xs px-2"
                        onClick={() => { setSelectedIncidentId(inc.id); setModalOpen(true); }}
                      >
                        Investigate
                      </Button>
                      {inc.status !== 'RESOLVED' && inc.status !== 'CLOSED' && (
                        <Button
                          variant="ghost"
                          size="sm"
                          className="text-slate-400 hover:text-emerald-400 h-7 text-xs px-2 gap-1"
                          onClick={() => resolveMutation.mutate(inc.id)}
                        >
                          <CheckCircle className="h-3 w-3" /> Resolve
                        </Button>
                      )}
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </motion.div>

      <IncidentDetailModal open={modalOpen} onOpenChange={setModalOpen} incidentId={selectedIncidentId} />
    </div>
  );
};
