import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { Key, RefreshCw, CheckCircle2, XCircle, Clock } from 'lucide-react';
import { marketplaceService } from '@/services/marketplaceService';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';

export const LicensePage: React.FC = () => {
  const { data: licenses = [], isLoading, refetch } = useQuery({
    queryKey: ['licenses'],
    queryFn: marketplaceService.listLicenses,
  });

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-cyan-500/10 border border-cyan-500/20 shadow-neu-inset">
            <Key className="h-5 w-5 text-cyan-500" />
          </div>
          <div>
            <h1 className="text-2xl font-black text-slate-100 tracking-tight leading-none">Product Licenses</h1>
            <p className="text-slate-500 text-xs mt-1">Manage zero-trust cryptographic entitlement access keys</p>
          </div>
        </div>
        <Button variant="ghost" size="sm" onClick={() => refetch()} className="text-slate-400 hover:text-slate-200 border border-slate-800/60 gap-1.5">
          <RefreshCw className="h-3.5 w-3.5" /> Refresh
        </Button>
      </motion.div>

      {isLoading ? (
        <div className="space-y-4">
          {[1, 2, 3].map(i => <Skeleton key={i} className="h-20 rounded-2xl w-full" />)}
        </div>
      ) : licenses.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-800/60 bg-[#111821]/50 py-24 text-center">
          <Key className="h-10 w-10 mx-auto mb-3 text-slate-700" />
          <p className="text-slate-500 font-medium">No licenses found.</p>
        </div>
      ) : (
        <div className="grid gap-4">
          {licenses.map((license, i) => (
            <motion.div
              key={license.id}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05 }}
              className={`flex flex-col md:flex-row md:items-center justify-between p-5 rounded-2xl border ${
                license.is_active ? 'border-cyan-500/30 bg-[#111821]' : 'border-slate-800/60 bg-[#0B0F14]/50 opacity-70'
              } shadow-neu-raised`}
            >
              <div className="flex-1 mb-4 md:mb-0">
                <div className="flex items-center gap-2 mb-1">
                  <h3 className="text-sm font-bold text-slate-100">{license.product_name}</h3>
                  <span className="text-[10px] px-1.5 py-0.5 rounded-md border border-slate-700 bg-slate-800 text-slate-400">
                    {license.plan_name}
                  </span>
                </div>
                <div className="flex items-center gap-2 mt-2 text-xs font-mono">
                  <span className="text-slate-500">Key:</span>
                  <span className="text-slate-300 bg-black/40 px-2 py-0.5 rounded border border-slate-800 select-all">
                    {license.license_key}
                  </span>
                </div>
              </div>

              <div className="flex items-center gap-6 md:border-l border-slate-800/60 md:pl-6">
                <div>
                  <span className="block text-[10px] uppercase tracking-wider text-slate-500 mb-1">Created</span>
                  <div className="flex items-center gap-1.5 text-xs text-slate-300 font-mono">
                    <Clock className="h-3 w-3 text-slate-600" />
                    {new Date(license.created_at).toLocaleDateString()}
                  </div>
                </div>
                <div>
                  <span className="block text-[10px] uppercase tracking-wider text-slate-500 mb-1">Expires</span>
                  <div className="flex items-center gap-1.5 text-xs text-slate-300 font-mono">
                    <Clock className="h-3 w-3 text-slate-600" />
                    {license.expires_at ? new Date(license.expires_at).toLocaleDateString() : 'Never'}
                  </div>
                </div>
                <div className="min-w-[80px] text-right">
                  {license.is_active ? (
                    <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-400 bg-emerald-400/10 px-2.5 py-1 rounded-lg border border-emerald-500/20">
                      <CheckCircle2 className="h-3.5 w-3.5" /> Active
                    </div>
                  ) : (
                    <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-red-400 bg-red-400/10 px-2.5 py-1 rounded-lg border border-red-500/20">
                      <XCircle className="h-3.5 w-3.5" /> Revoked
                    </div>
                  )}
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      )}
    </div>
  );
};
