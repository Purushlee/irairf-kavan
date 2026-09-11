
import React from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { Cpu, Ban, CheckCircle } from 'lucide-react';
import { deviceService } from '@/services/platformService';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { toast } from 'sonner';

const STATUS_STYLE: Record<string, string> = {
  ONLINE:       'text-emerald-400 bg-emerald-400/10',
  OFFLINE:      'text-slate-400 bg-slate-400/10',
  UNRESPONSIVE: 'text-orange-400 bg-orange-400/10',
  BLOCKED:      'text-red-400 bg-red-400/10',
  PENDING:      'text-blue-400 bg-blue-400/10',
};

const RISK_COLOR: Record<string, string> = {
  LOW:      'bg-emerald-500',
  MEDIUM:   'bg-yellow-500',
  HIGH:     'bg-orange-500',
  CRITICAL: 'bg-red-500',
};

export const DevicesPage: React.FC = () => {
  const qc = useQueryClient();
  const { data: devices, isLoading } = useQuery({ queryKey: ['devices'], queryFn: deviceService.list });

  const blockMutation   = useMutation({ mutationFn: deviceService.block,   onSuccess: () => { qc.invalidateQueries({ queryKey: ['devices'] }); toast.success('Device blocked'); } });
  const unblockMutation = useMutation({ mutationFn: deviceService.unblock, onSuccess: () => { qc.invalidateQueries({ queryKey: ['devices'] }); toast.success('Device unblocked'); } });

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Cpu className="h-6 w-6 text-amber-500" />
          <div>
            <h1 className="text-2xl font-black text-slate-100 tracking-tight leading-none">Device Registry</h1>
            <p className="text-slate-500 text-xs mt-1">Manage registered devices and KAVAN Agent endpoints</p>
          </div>
        </div>
      </motion.div>

      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="rounded-2xl border border-slate-900/60 bg-[#111821] shadow-neu-raised overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow className="border-slate-800 hover:bg-transparent">
              <TableHead className="text-slate-400">Device</TableHead>
              <TableHead className="text-slate-400">OS</TableHead>
              <TableHead className="text-slate-400">IP</TableHead>
              <TableHead className="text-slate-400">Last Seen</TableHead>
              <TableHead className="text-slate-400">Status</TableHead>
              <TableHead className="text-slate-400">Risk</TableHead>
              <TableHead className="text-slate-400 text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading && [1,2,3].map(i => (
              <TableRow key={i} className="border-slate-800">
                {[1,2,3,4,5,6,7].map(j => <TableCell key={j}><Skeleton className="h-5 w-full" /></TableCell>)}
              </TableRow>
            ))}
            {!isLoading && devices?.map(device => (
              <TableRow key={device.id} className="border-slate-800 hover:bg-slate-800/30">
                <TableCell>
                  <p className="font-medium text-slate-200 font-mono text-sm">{device.hostname}</p>
                  <p className="text-xs text-slate-600">{device.agent_version ? `Agent v${device.agent_version}` : 'No agent'}</p>
                </TableCell>
                <TableCell className="text-slate-400 text-sm">{device.os || '—'}</TableCell>
                <TableCell className="text-slate-400 font-mono text-xs">{device.ip_address || '—'}</TableCell>
                <TableCell className="text-slate-500 text-sm">
                  {device.last_seen ? new Date(device.last_seen).toLocaleString() : '—'}
                </TableCell>
                <TableCell>
                  <span className={`text-xs font-medium px-2 py-0.5 rounded ${STATUS_STYLE[device.status] ?? ''}`}>
                    {device.status}
                  </span>
                </TableCell>
                <TableCell>
                  <div className="flex items-center gap-2">
                    <div className="h-1.5 w-16 rounded-full bg-slate-800">
                      <div
                        className={`h-full rounded-full ${RISK_COLOR[device.risk_level] ?? 'bg-slate-600'}`}
                        style={{ width: `${device.risk_score}%` }}
                      />
                    </div>
                    <span className="text-xs text-slate-500">{device.risk_score}</span>
                  </div>
                </TableCell>
                <TableCell className="text-right">
                  {device.status === 'BLOCKED'
                    ? <Button variant="ghost" size="sm" className="text-emerald-400 h-7 text-xs gap-1"
                        onClick={() => unblockMutation.mutate(device.id)}>
                        <CheckCircle className="h-3 w-3" /> Unblock
                      </Button>
                    : <Button variant="ghost" size="sm" className="text-red-400 h-7 text-xs gap-1"
                        onClick={() => blockMutation.mutate(device.id)}>
                        <Ban className="h-3 w-3" /> Block
                      </Button>
                  }
                </TableCell>
              </TableRow>
            ))}
            {!isLoading && !devices?.length && (
              <TableRow className="border-slate-800">
                <TableCell colSpan={7} className="text-center py-12 text-slate-600">
                  <Cpu className="h-8 w-8 mx-auto mb-2 opacity-30" />No devices registered
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </motion.div>
    </div>
  );
};
