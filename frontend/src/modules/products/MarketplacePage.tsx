import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion, AnimatePresence } from 'framer-motion';
import { Store, Loader2, Check, X, Shield, ArrowRight } from 'lucide-react';
import { marketplaceService } from '@/services/marketplaceService';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { toast } from 'sonner';
import type { ProductPlan } from '@/types/platform';

export const MarketplacePage: React.FC = () => {
  const qc = useQueryClient();
  const [selectedPlan, setSelectedPlan] = useState<ProductPlan | null>(null);

  const { data: plans = [], isLoading } = useQuery({
    queryKey: ['marketplace-plans'],
    queryFn: marketplaceService.listPlans,
  });

  const subscribeMutation = useMutation({
    mutationFn: (planId: string) => marketplaceService.subscribe(planId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['subscriptions'] });
      toast.success('Successfully subscribed to plan!');
      setSelectedPlan(null);
    },
    onError: (err: any) => {
      toast.error(err?.response?.data?.message || 'Failed to subscribe');
    },
  });

  const activePlans = plans.filter(p => p.status === 'ACTIVE');

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Page Header */}
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center gap-3">
        <div className="p-2.5 rounded-xl bg-indigo-500/10 border border-indigo-500/20 shadow-neu-inset">
          <Store className="h-5 w-5 text-indigo-500" />
        </div>
        <div>
          <h1 className="text-2xl font-black text-slate-100 tracking-tight leading-none">Marketplace</h1>
          <p className="text-slate-500 text-xs mt-1">Discover and subscribe to platform features and security products</p>
        </div>
      </motion.div>

      {/* Grid */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3].map(i => <Skeleton key={i} className="h-64 rounded-2xl" />)}
        </div>
      ) : activePlans.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-800/60 bg-[#111821]/50 py-24 text-center">
          <Store className="h-10 w-10 mx-auto mb-3 text-slate-700" />
          <p className="text-slate-500 font-medium">No active plans available in the marketplace.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {activePlans.map((plan, i) => (
            <motion.div
              key={plan.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05 }}
              className="flex flex-col rounded-2xl border border-slate-800/60 bg-[#111821] shadow-neu-raised hover:border-indigo-500/30 transition-all p-5"
            >
              <div className="mb-4">
                <span className="text-[10px] font-bold px-2 py-0.5 rounded-md border bg-indigo-500/10 text-indigo-400 border-indigo-500/20 uppercase">
                  {plan.product_name}
                </span>
                <h3 className="text-lg font-bold text-slate-100 mt-2">{plan.name}</h3>
                <p className="text-xs text-slate-500 mt-1 h-8 line-clamp-2">{plan.description}</p>
              </div>

              <div className="my-4 pb-4 border-b border-slate-800/60 flex items-end gap-1">
                <span className="text-2xl font-black text-slate-100">${plan.price}</span>
                <span className="text-xs text-slate-500 mb-1">/{plan.billing_interval.toLowerCase()}</span>
              </div>

              <div className="flex-1 space-y-2 mb-6">
                {plan.trial_days > 0 && (
                  <div className="flex items-center gap-2 text-xs text-emerald-400">
                    <Check className="h-4 w-4" />
                    <span>{plan.trial_days}-day free trial included</span>
                  </div>
                )}
                <div className="flex items-center gap-2 text-xs text-slate-400">
                  <Shield className="h-4 w-4 text-slate-500" />
                  <span>Enterprise-grade security</span>
                </div>
              </div>

              <Button
                onClick={() => setSelectedPlan(plan)}
                className="w-full bg-indigo-500 hover:bg-indigo-400 text-white font-bold gap-2"
              >
                Subscribe <ArrowRight className="h-4 w-4" />
              </Button>
            </motion.div>
          ))}
        </div>
      )}

      {/* Subscribe Modal */}
      <AnimatePresence>
        {selectedPlan && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            <motion.div
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
              className="absolute inset-0 bg-black/60 backdrop-blur-sm"
              onClick={() => !subscribeMutation.isPending && setSelectedPlan(null)}
            />
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 8 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 8 }}
              className="relative z-10 w-full max-w-md rounded-2xl border border-slate-800/60 bg-[#111821] shadow-2xl p-6 space-y-5"
            >
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-bold text-slate-100">Confirm Subscription</h2>
                <button
                  onClick={() => setSelectedPlan(null)}
                  disabled={subscribeMutation.isPending}
                  className="text-slate-500 hover:text-slate-200"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="space-y-4 bg-[#0B0F14] p-4 rounded-xl border border-slate-800/60">
                <div>
                  <p className="text-xs text-slate-500">Product</p>
                  <p className="font-semibold text-slate-200">{selectedPlan.product_name}</p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Plan</p>
                  <p className="font-semibold text-slate-200">{selectedPlan.name}</p>
                </div>
                <div className="pt-2 border-t border-slate-800/60">
                  <p className="text-xs text-slate-500">Total Price</p>
                  <p className="text-xl font-bold text-emerald-400">
                    ${selectedPlan.price} <span className="text-sm font-normal text-slate-500">/{selectedPlan.billing_interval.toLowerCase()}</span>
                  </p>
                </div>
              </div>

              <div className="flex gap-3">
                <Button
                  variant="ghost"
                  className="flex-1 text-slate-400 border border-slate-800/60"
                  onClick={() => setSelectedPlan(null)}
                  disabled={subscribeMutation.isPending}
                >
                  Cancel
                </Button>
                <Button
                  className="flex-1 bg-indigo-500 hover:bg-indigo-400 text-white font-semibold"
                  disabled={subscribeMutation.isPending}
                  onClick={() => subscribeMutation.mutate(selectedPlan.id)}
                >
                  {subscribeMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Confirm Payment'}
                </Button>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
};
