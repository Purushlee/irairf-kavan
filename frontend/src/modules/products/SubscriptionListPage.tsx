import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion, AnimatePresence } from 'framer-motion';
import { CreditCard, Loader2, RefreshCw, X, AlertTriangle } from 'lucide-react';
import { marketplaceService } from '@/services/marketplaceService';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { toast } from 'sonner';
import type { Subscription } from '@/types/platform';

export const SubscriptionListPage: React.FC = () => {
  const qc = useQueryClient();
  const [cancelTarget, setCancelTarget] = useState<Subscription | null>(null);

  const { data: subscriptions = [], isLoading, refetch } = useQuery({
    queryKey: ['subscriptions'],
    queryFn: marketplaceService.listSubscriptions,
  });

  const cancelMutation = useMutation({
    mutationFn: (id: string) => marketplaceService.cancelSubscription(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['subscriptions'] });
      qc.invalidateQueries({ queryKey: ['licenses'] });
      toast.success('Subscription canceled successfully');
      setCancelTarget(null);
    },
    onError: (err: any) => {
      toast.error(err?.response?.data?.message || 'Failed to cancel subscription');
    },
  });

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'ACTIVE': return 'text-emerald-400 bg-emerald-400/10 border-emerald-500/20';
      case 'TRIALING': return 'text-amber-400 bg-amber-400/10 border-amber-500/20';
      case 'CANCELED': return 'text-red-400 bg-red-400/10 border-red-500/20';
      case 'EXPIRED': return 'text-slate-400 bg-slate-400/10 border-slate-500/20';
      default: return 'text-blue-400 bg-blue-400/10 border-blue-500/20';
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-violet-500/10 border border-violet-500/20 shadow-neu-inset">
            <CreditCard className="h-5 w-5 text-violet-500" />
          </div>
          <div>
            <h1 className="text-2xl font-black text-slate-100 tracking-tight leading-none">Subscriptions</h1>
            <p className="text-slate-500 text-xs mt-1">Manage your active product subscriptions and billing</p>
          </div>
        </div>
        <Button variant="ghost" size="sm" onClick={() => refetch()} className="text-slate-400 hover:text-slate-200 border border-slate-800/60 gap-1.5">
          <RefreshCw className="h-3.5 w-3.5" /> Refresh
        </Button>
      </motion.div>

      {isLoading ? (
        <div className="space-y-4">
          {[1, 2, 3].map(i => <Skeleton key={i} className="h-24 rounded-2xl w-full" />)}
        </div>
      ) : subscriptions.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-800/60 bg-[#111821]/50 py-24 text-center">
          <CreditCard className="h-10 w-10 mx-auto mb-3 text-slate-700" />
          <p className="text-slate-500 font-medium">You don't have any subscriptions yet.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {subscriptions.map((sub, i) => (
            <motion.div
              key={sub.id}
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.05 }}
              className="flex items-center justify-between p-5 rounded-2xl border border-slate-800/60 bg-[#111821] shadow-neu-raised"
            >
              <div className="flex-1">
                <div className="flex items-center gap-3 mb-1">
                  <h3 className="text-lg font-bold text-slate-100">{sub.product_name}</h3>
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-md border ${getStatusColor(sub.status)}`}>
                    {sub.status}
                  </span>
                </div>
                <p className="text-sm text-slate-400">{sub.plan_name}</p>
                
                <div className="flex items-center gap-6 mt-3 text-xs text-slate-500 font-mono">
                  <div>
                    <span className="block text-[10px] uppercase tracking-wider text-slate-600 mb-0.5">Start Date</span>
                    {sub.start_date ? new Date(sub.start_date).toLocaleDateString() : 'N/A'}
                  </div>
                  <div>
                    <span className="block text-[10px] uppercase tracking-wider text-slate-600 mb-0.5">End Date</span>
                    {sub.end_date ? new Date(sub.end_date).toLocaleDateString() : 'N/A'}
                  </div>
                  {sub.trial_end && sub.status === 'TRIALING' && (
                    <div className="text-amber-500/80">
                      <span className="block text-[10px] uppercase tracking-wider text-amber-500/60 mb-0.5">Trial Ends</span>
                      {new Date(sub.trial_end).toLocaleDateString()}
                    </div>
                  )}
                </div>
              </div>
              
              <div className="flex items-center gap-3">
                {(sub.status === 'ACTIVE' || sub.status === 'TRIALING') && (
                  <Button
                    variant="outline"
                    className="border-red-500/30 text-red-400 hover:bg-red-500/10 hover:text-red-300"
                    onClick={() => setCancelTarget(sub)}
                  >
                    Cancel
                  </Button>
                )}
              </div>
            </motion.div>
          ))}
        </div>
      )}

      {/* Cancel Modal */}
      <AnimatePresence>
        {cancelTarget && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            <motion.div
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
              className="absolute inset-0 bg-black/60 backdrop-blur-sm"
              onClick={() => !cancelMutation.isPending && setCancelTarget(null)}
            />
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 8 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 8 }}
              className="relative z-10 w-full max-w-md rounded-2xl border border-red-900/40 bg-[#111821] shadow-2xl p-6 space-y-5"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="h-5 w-5 text-red-500" />
                  <h2 className="text-lg font-bold text-slate-100">Cancel Subscription</h2>
                </div>
                <button
                  onClick={() => setCancelTarget(null)}
                  disabled={cancelMutation.isPending}
                  className="text-slate-500 hover:text-slate-200"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="text-sm text-slate-300">
                Are you sure you want to cancel your subscription to <span className="font-bold text-slate-100">{cancelTarget.product_name} - {cancelTarget.plan_name}</span>?
                <br /><br />
                <span className="text-red-400 font-semibold">Warning:</span> Cancellation is immediate and will instantly revoke associated product licenses and access.
              </div>

              <div className="flex gap-3">
                <Button
                  variant="ghost"
                  className="flex-1 text-slate-400 border border-slate-800/60"
                  onClick={() => setCancelTarget(null)}
                  disabled={cancelMutation.isPending}
                >
                  Keep Subscription
                </Button>
                <Button
                  className="flex-1 bg-red-500 hover:bg-red-400 text-white font-semibold"
                  disabled={cancelMutation.isPending}
                  onClick={() => cancelMutation.mutate(cancelTarget.id)}
                >
                  {cancelMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Yes, Cancel'}
                </Button>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
};
