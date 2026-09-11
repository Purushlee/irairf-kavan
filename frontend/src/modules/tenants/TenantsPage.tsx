
import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { Building2, Plus, MoreHorizontal, Ban, CheckCircle, Edit } from 'lucide-react';
import { tenantService } from '@/services/platformService';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { toast } from 'sonner';
import { TenantModal } from './TenantModal';

const STATUS_BADGE: Record<string, string> = {
  ACTIVE:    'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
  TRIAL:     'bg-blue-500/10 text-blue-400 border-blue-500/20',
  SUSPENDED: 'bg-red-500/10 text-red-400 border-red-500/20',
  DELETED:   'bg-slate-500/10 text-slate-500 border-slate-500/20',
};

const PLAN_BADGE: Record<string, string> = {
  FREE:       'bg-slate-700 text-slate-300',
  STARTER:    'bg-blue-900/60 text-blue-300',
  PRO:        'bg-violet-900/60 text-violet-300',
  ENTERPRISE: 'bg-amber-900/60 text-amber-300',
};

export const TenantsPage: React.FC = () => {
  const qc = useQueryClient();
  const { data: tenants, isLoading } = useQuery({ queryKey: ['tenants'], queryFn: tenantService.list });
  
  const [modalOpen, setModalOpen] = useState(false);
  const [editingTenant, setEditingTenant] = useState<any>(null);

  const suspendMutation = useMutation({
    mutationFn: (id: string) => tenantService.suspend(id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['tenants'] }); toast.success('Tenant suspended'); },
    onError: () => toast.error('Failed to suspend tenant'),
  });

  const activateMutation = useMutation({
    mutationFn: (id: string) => tenantService.activate(id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['tenants'] }); toast.success('Tenant activated'); },
    onError: () => toast.error('Failed to activate tenant'),
  });

  const handleCreate = () => {
    setEditingTenant(null);
    setModalOpen(true);
  };

  const handleEdit = (tenant: any) => {
    setEditingTenant(tenant);
    setModalOpen(true);
  };

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Building2 className="h-6 w-6 text-amber-500" />
          <div>
            <h1 className="text-2xl font-black text-slate-100 tracking-tight leading-none">Tenant Management</h1>
            <p className="text-slate-500 text-xs mt-1">Manage all organizational tenants</p>
          </div>
        </div>
        <Button size="sm" className="gap-2" onClick={handleCreate}>
          <Plus className="h-4 w-4" /> New Tenant
        </Button>
      </motion.div>

      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="rounded-2xl border border-slate-900/60 bg-[#111821] shadow-neu-raised overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow className="border-slate-800 hover:bg-transparent">
              <TableHead className="text-slate-400">Tenant</TableHead>
              <TableHead className="text-slate-400">Plan</TableHead>
              <TableHead className="text-slate-400">Status</TableHead>
              <TableHead className="text-slate-400">Users</TableHead>
              <TableHead className="text-slate-400">Created</TableHead>
              <TableHead className="text-slate-400 text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading && [1,2,3,4].map(i => (
              <TableRow key={i} className="border-slate-800">
                {[1,2,3,4,5,6].map(j => <TableCell key={j}><Skeleton className="h-5 w-full" /></TableCell>)}
              </TableRow>
            ))}
            {!isLoading && tenants?.map(tenant => (
              <TableRow key={tenant.id} className="border-slate-800 hover:bg-slate-800/30">
                <TableCell>
                  <div>
                    <p className="font-medium text-slate-200">{tenant.name}</p>
                    <p className="text-xs text-slate-500">{tenant.primary_domain || tenant.slug}</p>
                  </div>
                </TableCell>
                <TableCell>
                  <span className={`text-xs font-medium px-2 py-0.5 rounded ${PLAN_BADGE[tenant.plan] ?? ''}`}>
                    {tenant.plan}
                  </span>
                </TableCell>
                <TableCell>
                  <span className={`text-xs font-medium px-2 py-1 rounded border ${STATUS_BADGE[tenant.status] ?? ''}`}>
                    {tenant.status}
                  </span>
                </TableCell>
                <TableCell className="text-slate-300">{tenant.user_count ?? '—'}</TableCell>
                <TableCell className="text-slate-500 text-sm">
                  {new Date(tenant.created_at).toLocaleDateString()}
                </TableCell>
                <TableCell className="text-right">
                  <div className="flex items-center justify-end gap-1">
                    <Button variant="ghost" size="sm" className="text-blue-400 hover:text-blue-300 hover:bg-blue-400/10 h-7 w-7 p-0"
                      onClick={() => handleEdit(tenant)}>
                      <Edit className="h-3.5 w-3.5" />
                    </Button>
                    {tenant.status === 'ACTIVE' ? (
                      <Button variant="ghost" size="sm" className="text-red-400 hover:text-red-300 hover:bg-red-400/10 h-7 text-xs gap-1"
                        onClick={() => suspendMutation.mutate(tenant.id)}>
                        <Ban className="h-3 w-3" /> Suspend
                      </Button>
                    ) : (
                      <Button variant="ghost" size="sm" className="text-emerald-400 hover:text-emerald-300 hover:bg-emerald-400/10 h-7 text-xs gap-1"
                        onClick={() => activateMutation.mutate(tenant.id)}>
                        <CheckCircle className="h-3 w-3" /> Activate
                      </Button>
                    )}
                  </div>
                </TableCell>
              </TableRow>
            ))}
            {!isLoading && !tenants?.length && (
              <TableRow className="border-slate-800">
                <TableCell colSpan={6} className="text-center py-12 text-slate-600">
                  <Building2 className="h-8 w-8 mx-auto mb-2 opacity-30" />
                  No tenants yet
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </motion.div>

      <TenantModal open={modalOpen} onOpenChange={setModalOpen} tenant={editingTenant} />
    </div>
  );
};
