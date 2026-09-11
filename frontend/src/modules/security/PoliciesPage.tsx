
import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { FileText, ToggleLeft, ToggleRight, Plus } from 'lucide-react';
import { securityService } from '@/services/platformService';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { toast } from 'sonner';
import { PolicyModal } from './PolicyModal';

const TYPE_STYLE: Record<string, string> = {
  ACCESS:       'text-violet-400 bg-violet-400/10',
  SESSION:      'text-blue-400 bg-blue-400/10',
  MFA:          'text-emerald-400 bg-emerald-400/10',
  IP_ALLOWLIST: 'text-cyan-400 bg-cyan-400/10',
  DEVICE_TRUST: 'text-amber-400 bg-amber-400/10',
  RATE_LIMIT:   'text-orange-400 bg-orange-400/10',
};

export const PoliciesPage: React.FC = () => {
  const qc = useQueryClient();
  const { data: policies, isLoading } = useQuery({ queryKey: ['policies'], queryFn: securityService.listPolicies });
  
  const [modalOpen, setModalOpen] = useState(false);

  const toggleMutation = useMutation({
    mutationFn: securityService.togglePolicy,
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['policies'] }); toast.success('Policy updated'); },
  });

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <FileText className="h-6 w-6 text-amber-500" />
          <div>
            <h1 className="text-2xl font-black text-slate-100 tracking-tight leading-none">Security Policies</h1>
            <p className="text-slate-500 text-xs mt-1">Zero Trust access control and endpoint security policies</p>
          </div>
        </div>
        <Button size="sm" className="gap-2" onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" /> New Policy
        </Button>
      </motion.div>

      {isLoading ? (
        <div className="space-y-3">{[1,2,3].map(i => <Skeleton key={i} className="h-24 w-full rounded-2xl" />)}</div>
      ) : (
        <div className="space-y-4">
          {policies?.map((policy, i) => (
            <motion.div key={policy.id} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}
              className={`rounded-2xl border transition-all p-5 shadow-neu-raised ${policy.is_active ? 'border-slate-900/60 bg-[#111821]' : 'border-slate-950 bg-[#111821]/40 opacity-60'}`}>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <span className={`text-xs font-bold px-2 py-0.5 rounded ${TYPE_STYLE[policy.policy_type] ?? 'text-slate-400 bg-slate-400/10'}`}>
                    {policy.policy_type.replace('_', ' ')}
                  </span>
                  <div>
                    <p className="font-medium text-slate-200">{policy.name}</p>
                    {policy.description && <p className="text-xs text-slate-500">{policy.description}</p>}
                  </div>
                </div>
                <Button variant="ghost" size="sm" onClick={() => toggleMutation.mutate(policy.id)}
                  className={`gap-2 h-8 ${policy.is_active ? 'text-emerald-400 hover:text-emerald-300' : 'text-slate-500 hover:text-slate-300'}`}>
                  {policy.is_active ? <ToggleRight className="h-5 w-5" /> : <ToggleLeft className="h-5 w-5" />}
                  {policy.is_active ? 'Active' : 'Inactive'}
                </Button>
              </div>
            </motion.div>
          ))}
          {!policies?.length && (
            <div className="rounded-2xl border border-slate-900/60 bg-[#111821] shadow-neu-raised py-16 text-center text-slate-500">
              <FileText className="h-8 w-8 mx-auto mb-2 opacity-30 text-amber-500" />No policies defined
            </div>
          )}
        </div>
      )}
      
      <PolicyModal open={modalOpen} onOpenChange={setModalOpen} />
    </div>
  );
};
