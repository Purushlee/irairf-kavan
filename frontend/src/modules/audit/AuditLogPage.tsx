
import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { ClipboardList, ShieldCheck, ShieldAlert, Download } from 'lucide-react';
import { auditService } from '@/services/auditService';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';

export const AuditLogPage: React.FC = () => {
  const [search, setSearch] = useState('');

  const { data: events, isLoading } = useQuery({
    queryKey: ['audit-events'],
    queryFn: auditService.list,
    refetchInterval: 15000,
  });

  const filtered = events?.filter(e =>
    !search ||
    e.event_type.toLowerCase().includes(search.toLowerCase()) ||
    (e.user_email ?? '').toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="px-6 py-8 max-w-7xl mx-auto">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <ClipboardList className="h-6 w-6 text-slate-400" />
          <div>
            <h1 className="text-xl font-bold text-slate-100">Audit Logs</h1>
            <p className="text-slate-500 text-xs">Immutable IAM event trail — append-only</p>
          </div>
        </div>
        <Button variant="outline" size="sm" className="gap-2 border-slate-700 text-slate-400">
          <Download className="h-3.5 w-3.5" /> Export
        </Button>
      </motion.div>

      <div className="mb-4">
        <Input
          placeholder="Search by event type or user email..."
          value={search}
          onChange={e => setSearch(e.target.value)}
          className="bg-slate-900 border-slate-700 text-slate-200 max-w-sm"
        />
      </div>

      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="rounded-xl border border-slate-800 overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow className="border-slate-800 hover:bg-transparent">
              <TableHead className="text-slate-400">Event</TableHead>
              <TableHead className="text-slate-400">User</TableHead>
              <TableHead className="text-slate-400">IP Address</TableHead>
              <TableHead className="text-slate-400">Result</TableHead>
              <TableHead className="text-slate-400">Time</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading && [1,2,3,4,5].map(i => (
              <TableRow key={i} className="border-slate-800">
                {[1,2,3,4,5].map(j => <TableCell key={j}><Skeleton className="h-5 w-full" /></TableCell>)}
              </TableRow>
            ))}
            {!isLoading && filtered?.map(event => (
              <TableRow key={event.id} className="border-slate-800 hover:bg-slate-800/20">
                <TableCell className="font-mono text-xs text-slate-300">{event.event_type}</TableCell>
                <TableCell className="text-sm text-slate-400">{event.user_email || '—'}</TableCell>
                <TableCell className="font-mono text-xs text-slate-500">{event.ip_address || '—'}</TableCell>
                <TableCell>
                  {event.success ? (
                    <span className="flex items-center gap-1 text-xs text-emerald-400">
                      <ShieldCheck className="h-3 w-3" /> Success
                    </span>
                  ) : (
                    <span className="flex items-center gap-1 text-xs text-red-400">
                      <ShieldAlert className="h-3 w-3" /> {event.failure_reason || 'Failed'}
                    </span>
                  )}
                </TableCell>
                <TableCell className="text-xs text-slate-500">
                  {new Date(event.created_at).toLocaleString()}
                </TableCell>
              </TableRow>
            ))}
            {!isLoading && !filtered?.length && (
              <TableRow className="border-slate-800">
                <TableCell colSpan={5} className="text-center py-12 text-slate-600">
                  <ClipboardList className="h-8 w-8 mx-auto mb-2 opacity-30" />No audit events
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </motion.div>
    </div>
  );
};
