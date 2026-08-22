
import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { ShieldAlert, CheckCircle } from 'lucide-react';
import { securityService } from '@/services/platformService';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { toast } from 'sonner';
import { IncidentDetailModal } from './IncidentDetailModal';

const SEV_STYLE: Record<string, string> = {
  CRITICAL: 'text-red-400 border-red-500/30 bg-red-500/10',
  HIGH:     'text-orange-400 border-orange-500/30 bg-orange-500/10',
  MEDIUM:   'text-yellow-400 border-yellow-500/30 bg-yellow-500/10',
  LOW:      'text-emerald-400 border-emerald-500/30 bg-emerald-500/10',
};

const STATUS_STYLE: Record<string, string> = {
  OPEN:        'text-red-400 bg-red-400/10',
  IN_PROGRESS: 'text-orange-400 bg-orange-400/10',
  RESOLVED:    'text-emerald-400 bg-emerald-400/10',
  CLOSED:      'text-slate-400 bg-slate-400/10',
};

export const IncidentsPage: React.FC = () => {
  const qc = useQueryClient();
  const { data: incidents, isLoading } = useQuery({ queryKey: ['incidents'], queryFn: () => securityService.listIncidents() });
  
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedIncidentId, setSelectedIncidentId] = useState<string | null>(null);

  const resolveMutation = useMutation({
    mutationFn: securityService.resolveIncident,
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['incidents'] }); toast.success('Incident resolved'); },
  });

  return (
    <div className="px-6 py-8 max-w-7xl mx-auto">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center gap-3 mb-6">
        <ShieldAlert className="h-6 w-6 text-orange-400" />
        <div>
          <h1 className="text-xl font-bold text-slate-100">Incidents</h1>
          <p className="text-slate-500 text-xs">Track and respond to security incidents</p>
        </div>
      </motion.div>

      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="rounded-xl border border-slate-800 overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow className="border-slate-800 hover:bg-transparent">
              <TableHead className="text-slate-400">Title</TableHead>
              <TableHead className="text-slate-400">Severity</TableHead>
              <TableHead className="text-slate-400">Status</TableHead>
              <TableHead className="text-slate-400">Created</TableHead>
              <TableHead className="text-slate-400 text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading && [1,2,3].map(i => (
              <TableRow key={i} className="border-slate-800">
                {[1,2,3,4,5].map(j => <TableCell key={j}><Skeleton className="h-5 w-full" /></TableCell>)}
              </TableRow>
            ))}
            {!isLoading && incidents?.map(inc => (
              <TableRow key={inc.id} className="border-slate-800 hover:bg-slate-800/30">
                <TableCell className="font-medium text-slate-200">{inc.title}</TableCell>
                <TableCell>
                  <span className={`text-xs font-bold px-2 py-0.5 rounded border ${SEV_STYLE[inc.severity] ?? ''}`}>
                    {inc.severity}
                  </span>
                </TableCell>
                <TableCell>
                  <span className={`text-xs font-medium px-2 py-0.5 rounded ${STATUS_STYLE[inc.status] ?? ''}`}>
                    {inc.status.replace('_',' ')}
                  </span>
                </TableCell>
                <TableCell className="text-slate-500 text-sm">{new Date(inc.created_at).toLocaleDateString()}</TableCell>
                <TableCell className="text-right">
                  <div className="flex items-center justify-end gap-1">
                    <Button variant="ghost" size="sm" className="text-blue-400 h-7 text-xs gap-1"
                      onClick={() => { setSelectedIncidentId(inc.id); setModalOpen(true); }}>
                      Investigate
                    </Button>
                    {inc.status !== 'RESOLVED' && inc.status !== 'CLOSED' && (
                      <Button variant="ghost" size="sm" className="text-emerald-400 h-7 text-xs gap-1"
                        onClick={() => resolveMutation.mutate(inc.id)}>
                        <CheckCircle className="h-3 w-3" /> Resolve
                      </Button>
                    )}
                  </div>
                </TableCell>
              </TableRow>
            ))}
            {!isLoading && !incidents?.length && (
              <TableRow className="border-slate-800">
                <TableCell colSpan={5} className="text-center py-12 text-slate-600">
                  <ShieldAlert className="h-8 w-8 mx-auto mb-2 opacity-30" />No incidents
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </motion.div>

      <IncidentDetailModal open={modalOpen} onOpenChange={setModalOpen} incidentId={selectedIncidentId} />
    </div>
  );
};
