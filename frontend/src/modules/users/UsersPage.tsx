
import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { Users, Plus, ShieldOff, ShieldCheck, LogOut, Key } from 'lucide-react';
import { userService } from '@/services/platformService';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { toast } from 'sonner';
import { UserModal } from './UserModal';

const STATUS_STYLE: Record<string, string> = {
  ACTIVE:    'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
  PENDING:   'bg-blue-500/10 text-blue-400 border-blue-500/20',
  DISABLED:  'bg-red-500/10 text-red-400 border-red-500/20',
  LOCKED:    'bg-orange-500/10 text-orange-400 border-orange-500/20',
  SUSPENDED: 'bg-slate-500/10 text-slate-400 border-slate-500/20',
};

const ROLE_STYLE: Record<string, string> = {
  SUPER_ADMIN:      'text-amber-400',
  TENANT_ADMIN:     'text-blue-400',
  SECURITY_ANALYST: 'text-emerald-400',
  DEVELOPER:        'text-purple-400',
  END_USER:         'text-slate-400',
};

export const UsersPage: React.FC = () => {
  const qc = useQueryClient();
  const { data: users, isLoading } = useQuery({ queryKey: ['users'], queryFn: userService.list });
  
  const [modalOpen, setModalOpen] = useState(false);

  const disableMutation  = useMutation({ mutationFn: userService.disable,  onSuccess: () => { qc.invalidateQueries({ queryKey: ['users'] }); toast.success('User disabled'); } });
  const enableMutation   = useMutation({ mutationFn: userService.enable,   onSuccess: () => { qc.invalidateQueries({ queryKey: ['users'] }); toast.success('User enabled'); } });
  const logoutMutation   = useMutation({ mutationFn: userService.forceLogout, onSuccess: () => toast.success('Sessions revoked') });

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Users className="h-6 w-6 text-amber-500" />
          <div>
            <h1 className="text-2xl font-black text-slate-100 tracking-tight leading-none">User Management</h1>
            <p className="text-slate-500 text-xs mt-1">Manage users and access control rules</p>
          </div>
        </div>
        <Button size="sm" className="gap-2" onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" /> New User
        </Button>
      </motion.div>

      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="rounded-2xl border border-slate-900/60 bg-[#111821] shadow-neu-raised overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow className="border-slate-800 hover:bg-transparent">
              <TableHead className="text-slate-400">User</TableHead>
              <TableHead className="text-slate-400">Role</TableHead>
              <TableHead className="text-slate-400">Status</TableHead>
              <TableHead className="text-slate-400">Last Login</TableHead>
              <TableHead className="text-slate-400">MFA</TableHead>
              <TableHead className="text-slate-400 text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading && [1,2,3,4].map(i => (
              <TableRow key={i} className="border-slate-800">
                {[1,2,3,4,5,6].map(j => <TableCell key={j}><Skeleton className="h-5 w-full" /></TableCell>)}
              </TableRow>
            ))}
            {!isLoading && users?.map(user => (
              <TableRow key={user.id} className="border-slate-800 hover:bg-slate-800/30">
                <TableCell>
                  <div>
                    <p className="font-medium text-slate-200">{user.first_name} {user.last_name}</p>
                    <p className="text-xs text-slate-500">{user.email}</p>
                  </div>
                </TableCell>
                <TableCell>
                  <span className={`text-xs font-medium ${ROLE_STYLE[user.role] ?? 'text-slate-400'}`}>
                    {user.role?.replace(/_/g, ' ')}
                  </span>
                </TableCell>
                <TableCell>
                  <span className={`text-xs font-medium px-2 py-1 rounded border ${STATUS_STYLE[user.status ?? ''] ?? ''}`}>
                    {user.status}
                  </span>
                </TableCell>
                <TableCell className="text-slate-500 text-sm">
                  {user.last_login_at ? new Date(user.last_login_at).toLocaleDateString() : '—'}
                </TableCell>
                <TableCell>
                  {user.mfa_enabled
                    ? <ShieldCheck className="h-4 w-4 text-emerald-400" />
                    : <ShieldOff   className="h-4 w-4 text-slate-600" />
                  }
                </TableCell>
                <TableCell className="text-right">
                  <div className="flex items-center justify-end gap-1">
                    {user.status === 'ACTIVE'
                      ? <Button variant="ghost" size="sm" className="text-red-400 hover:text-red-300 hover:bg-red-400/10 h-7 text-xs"
                          onClick={() => disableMutation.mutate(user.id)}>Disable</Button>
                      : <Button variant="ghost" size="sm" className="text-emerald-400 hover:text-emerald-300 hover:bg-emerald-400/10 h-7 text-xs"
                          onClick={() => enableMutation.mutate(user.id)}>Enable</Button>
                    }
                    <Button variant="ghost" size="sm" className="text-slate-400 hover:text-slate-200 h-7 text-xs gap-1"
                      onClick={() => logoutMutation.mutate(user.id)}>
                      <LogOut className="h-3 w-3" /> Logout
                    </Button>
                  </div>
                </TableCell>
              </TableRow>
            ))}
            {!isLoading && !users?.length && (
              <TableRow className="border-slate-800">
                <TableCell colSpan={6} className="text-center py-12 text-slate-600">
                  <Users className="h-8 w-8 mx-auto mb-2 opacity-30" />No users found
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </motion.div>

      <UserModal open={modalOpen} onOpenChange={setModalOpen} />
    </div>
  );
};
