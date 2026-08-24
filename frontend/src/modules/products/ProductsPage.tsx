import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Package, Plus, Tag, ChevronRight, RefreshCw, Shield,
  Activity, Clock, ArrowUpCircle, AlertTriangle, CheckCircle2,
  XCircle, X, Loader2, Eye, GitBranch,
} from 'lucide-react';
import { productService } from '@/services/platformService';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { toast } from 'sonner';
import type { Product, ProductCategory, ProductVersion, VersionStatus } from '@/types/platform';

// ── Constants ─────────────────────────────────────────────────────────────

const TYPE_STYLE: Record<string, { bg: string; text: string; border: string }> = {
  SECURITY:   { bg: 'bg-amber-500/10',   text: 'text-amber-400',   border: 'border-amber-500/20' },
  MONITORING: { bg: 'bg-blue-500/10',    text: 'text-blue-400',    border: 'border-blue-500/20'  },
  COMPLIANCE: { bg: 'bg-violet-500/10',  text: 'text-violet-400',  border: 'border-violet-500/20'},
  NETWORK:    { bg: 'bg-cyan-500/10',    text: 'text-cyan-400',    border: 'border-cyan-500/20'  },
  IDENTITY:   { bg: 'bg-emerald-500/10', text: 'text-emerald-400', border: 'border-emerald-500/20'},
  OTHER:      { bg: 'bg-slate-500/10',   text: 'text-slate-400',   border: 'border-slate-500/20' },
};

const VERSION_BADGE: Record<VersionStatus, { label: string; className: string }> = {
  DRAFT:      { label: 'Draft',      className: 'text-slate-400 bg-slate-400/10 border-slate-600/30' },
  PUBLISHED:  { label: 'Published',  className: 'text-emerald-400 bg-emerald-400/10 border-emerald-500/20' },
  DEPRECATED: { label: 'Deprecated', className: 'text-amber-400 bg-amber-400/10 border-amber-500/20' },
  YANKED:     { label: 'Yanked',     className: 'text-red-400 bg-red-400/10 border-red-500/20' },
};

const PRODUCT_TYPES = ['SECURITY', 'MONITORING', 'COMPLIANCE', 'NETWORK', 'IDENTITY', 'OTHER'] as const;

// ── Create Product Modal ───────────────────────────────────────────────────

interface CreateProductModalProps {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  categories: ProductCategory[];
}

const CreateProductModal: React.FC<CreateProductModalProps> = ({ open, onOpenChange, categories }) => {
  const qc = useQueryClient();
  const [form, setForm] = useState({ name: '', slug: '', description: '', product_type: 'SECURITY', category_id: '' });

  const mutation = useMutation({
    mutationFn: productService.createProduct,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['products'] });
      toast.success('Product created successfully');
      onOpenChange(false);
      setForm({ name: '', slug: '', description: '', product_type: 'SECURITY', category_id: '' });
    },
    onError: () => toast.error('Failed to create product'),
  });

  const handleNameChange = (name: string) => {
    setForm(f => ({ ...f, name, slug: name.toLowerCase().replace(/\s+/g, '-').replace(/[^a-z0-9-]/g, '') }));
  };

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <motion.div
        initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        onClick={() => onOpenChange(false)}
      />
      <motion.div
        initial={{ opacity: 0, scale: 0.95, y: 8 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.95, y: 8 }}
        className="relative z-10 w-full max-w-md rounded-2xl border border-slate-800/60 bg-[#111821] shadow-2xl p-6 space-y-5"
      >
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Package className="h-5 w-5 text-amber-500" />
            <h2 className="text-lg font-bold text-slate-100">New Product</h2>
          </div>
          <button onClick={() => onOpenChange(false)} className="text-slate-500 hover:text-slate-200 transition-colors">
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Form */}
        <div className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5">Product Name *</label>
            <input
              value={form.name}
              onChange={e => handleNameChange(e.target.value)}
              placeholder="e.g. KAVAN SIEM"
              className="w-full rounded-xl bg-[#0B0F14] border border-slate-800/60 px-3 py-2 text-sm text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-amber-500/40 focus:ring-1 focus:ring-amber-500/20 transition-all"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5">Slug</label>
            <input
              value={form.slug}
              onChange={e => setForm(f => ({ ...f, slug: e.target.value }))}
              placeholder="kavan-siem"
              className="w-full rounded-xl bg-[#0B0F14] border border-slate-800/60 px-3 py-2 text-sm text-slate-400 placeholder:text-slate-600 focus:outline-none focus:border-amber-500/40 focus:ring-1 focus:ring-amber-500/20 font-mono transition-all"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1.5">Type *</label>
              <select
                value={form.product_type}
                onChange={e => setForm(f => ({ ...f, product_type: e.target.value }))}
                className="w-full rounded-xl bg-[#0B0F14] border border-slate-800/60 px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-amber-500/40 focus:ring-1 focus:ring-amber-500/20 transition-all"
              >
                {PRODUCT_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1.5">Category</label>
              <select
                value={form.category_id}
                onChange={e => setForm(f => ({ ...f, category_id: e.target.value }))}
                className="w-full rounded-xl bg-[#0B0F14] border border-slate-800/60 px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-amber-500/40 focus:ring-1 focus:ring-amber-500/20 transition-all"
              >
                <option value="">None</option>
                {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5">Description</label>
            <textarea
              value={form.description}
              onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
              placeholder="Short description..."
              rows={2}
              className="w-full rounded-xl bg-[#0B0F14] border border-slate-800/60 px-3 py-2 text-sm text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-amber-500/40 focus:ring-1 focus:ring-amber-500/20 transition-all resize-none"
            />
          </div>
        </div>

        <div className="flex gap-3 pt-1">
          <Button variant="ghost" className="flex-1 text-slate-400 hover:text-slate-200 border border-slate-800/60" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button
            className="flex-1 bg-amber-500 hover:bg-amber-400 text-black font-semibold"
            disabled={!form.name || !form.slug || mutation.isPending}
            onClick={() => mutation.mutate({ name: form.name, slug: form.slug, description: form.description, product_type: form.product_type as any, category_id: form.category_id || undefined })}
          >
            {mutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Create Product'}
          </Button>
        </div>
      </motion.div>
    </div>
  );
};

// ── Create Version Modal ───────────────────────────────────────────────────

interface CreateVersionModalProps {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  product: Product;
}

const CreateVersionModal: React.FC<CreateVersionModalProps> = ({ open, onOpenChange, product }) => {
  const qc = useQueryClient();
  const [form, setForm] = useState({ version: '', release_notes: '' });

  const mutation = useMutation({
    mutationFn: productService.createVersion,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['product-versions', product.id] });
      toast.success('Version created');
      onOpenChange(false);
      setForm({ version: '', release_notes: '' });
    },
    onError: () => toast.error('Failed to create version'),
  });

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <motion.div
        initial={{ opacity: 0 }} animate={{ opacity: 1 }}
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        onClick={() => onOpenChange(false)}
      />
      <motion.div
        initial={{ opacity: 0, scale: 0.95, y: 8 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        className="relative z-10 w-full max-w-sm rounded-2xl border border-slate-800/60 bg-[#111821] shadow-2xl p-6 space-y-5"
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <GitBranch className="h-5 w-5 text-amber-500" />
            <h2 className="text-lg font-bold text-slate-100">New Version</h2>
          </div>
          <button onClick={() => onOpenChange(false)} className="text-slate-500 hover:text-slate-200">
            <X className="h-4 w-4" />
          </button>
        </div>
        <p className="text-xs text-slate-500">Adding version to <span className="text-slate-300 font-medium">{product.name}</span></p>

        <div className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5">Version *</label>
            <input
              value={form.version}
              onChange={e => setForm(f => ({ ...f, version: e.target.value }))}
              placeholder="1.0.0"
              className="w-full rounded-xl bg-[#0B0F14] border border-slate-800/60 px-3 py-2 text-sm text-slate-200 placeholder:text-slate-600 font-mono focus:outline-none focus:border-amber-500/40 focus:ring-1 focus:ring-amber-500/20 transition-all"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5">Release Notes</label>
            <textarea
              value={form.release_notes}
              onChange={e => setForm(f => ({ ...f, release_notes: e.target.value }))}
              placeholder="What's new in this version..."
              rows={3}
              className="w-full rounded-xl bg-[#0B0F14] border border-slate-800/60 px-3 py-2 text-sm text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-amber-500/40 focus:ring-1 focus:ring-amber-500/20 transition-all resize-none"
            />
          </div>
        </div>

        <div className="flex gap-3">
          <Button variant="ghost" className="flex-1 text-slate-400 border border-slate-800/60" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button
            className="flex-1 bg-amber-500 hover:bg-amber-400 text-black font-semibold"
            disabled={!form.version || mutation.isPending}
            onClick={() => mutation.mutate({ product: product.id, version: form.version, release_notes: form.release_notes })}
          >
            {mutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Create'}
          </Button>
        </div>
      </motion.div>
    </div>
  );
};

// ── Product Detail Panel ───────────────────────────────────────────────────

interface ProductDetailPanelProps {
  product: Product;
  onClose: () => void;
}

const ProductDetailPanel: React.FC<ProductDetailPanelProps> = ({ product, onClose }) => {
  const qc = useQueryClient();
  const [versionModalOpen, setVersionModalOpen] = useState(false);

  const { data: versions = [], isLoading: versionsLoading } = useQuery({
    queryKey: ['product-versions', product.id],
    queryFn: () => productService.listVersions(product.id),
  });

  const publishMutation = useMutation({
    mutationFn: (id: string) => productService.publishVersion(id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['product-versions', product.id] }); toast.success('Version published'); },
    onError: () => toast.error('Failed to publish'),
  });

  const yankMutation = useMutation({
    mutationFn: (id: string) => productService.yankVersion(id, 'Yanked by admin'),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['product-versions', product.id] }); toast.success('Version yanked'); },
    onError: () => toast.error('Failed to yank'),
  });

  const typeStyle = TYPE_STYLE[product.product_type] ?? TYPE_STYLE.OTHER;

  return (
    <motion.div
      initial={{ opacity: 0, x: 20 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: 20 }}
      className="flex flex-col h-full rounded-2xl border border-slate-800/60 bg-[#111821] shadow-neu-raised overflow-hidden"
    >
      {/* Header */}
      <div className="flex items-start justify-between p-5 border-b border-slate-800/40">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-md border ${typeStyle.bg} ${typeStyle.text} ${typeStyle.border}`}>
              {product.product_type}
            </span>
            {product.category && (
              <span className="text-[10px] text-slate-500 font-medium">{product.category.name}</span>
            )}
          </div>
          <h2 className="text-lg font-bold text-slate-100 truncate">{product.name}</h2>
          <p className="text-xs font-mono text-slate-500">{product.slug}</p>
          {product.description && (
            <p className="text-xs text-slate-400 mt-2 line-clamp-2">{product.description}</p>
          )}
        </div>
        <button onClick={onClose} className="ml-3 flex-shrink-0 p-1.5 rounded-lg text-slate-500 hover:text-slate-200 hover:bg-slate-800 transition-colors">
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Current version pill */}
      {product.current_version && (
        <div className="px-5 py-3 border-b border-slate-800/40 flex items-center justify-between">
          <span className="text-xs text-slate-500">Current Version</span>
          <div className="flex items-center gap-2">
            <span className="text-sm font-mono font-bold text-emerald-400">v{product.current_version.version}</span>
            <span className={`text-[10px] px-1.5 py-0.5 rounded border font-semibold ${VERSION_BADGE[product.current_version.status]?.className}`}>
              {VERSION_BADGE[product.current_version.status]?.label}
            </span>
          </div>
        </div>
      )}

      {/* Versions list */}
      <div className="flex-1 overflow-y-auto p-5 space-y-3">
        <div className="flex items-center justify-between mb-2">
          <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-widest">Versions</h3>
          <Button
            size="sm"
            className="h-7 text-xs bg-amber-500/10 hover:bg-amber-500/20 text-amber-400 border border-amber-500/20 gap-1.5"
            onClick={() => setVersionModalOpen(true)}
          >
            <Plus className="h-3 w-3" /> Add Version
          </Button>
        </div>

        {versionsLoading ? (
          <div className="space-y-2">{[1,2,3].map(i => <Skeleton key={i} className="h-14 rounded-xl" />)}</div>
        ) : versions.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-800 py-10 text-center">
            <GitBranch className="h-6 w-6 mx-auto mb-2 text-slate-700" />
            <p className="text-xs text-slate-600">No versions yet</p>
            <button onClick={() => setVersionModalOpen(true)} className="text-xs text-amber-500 hover:text-amber-400 mt-1">
              Create first version →
            </button>
          </div>
        ) : (
          versions.map((v, i) => {
            const badge = VERSION_BADGE[v.status];
            return (
              <motion.div key={v.id} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.04 }}
                className="flex items-center justify-between p-3 rounded-xl bg-[#0B0F14] border border-slate-900/60 hover:border-slate-800/60 transition-all group">
                <div className="flex items-center gap-3">
                  <GitBranch className="h-3.5 w-3.5 text-slate-600 flex-shrink-0" />
                  <div>
                    <span className="text-sm font-mono font-semibold text-slate-200">v{v.version}</span>
                    {v.release_notes && <p className="text-[10px] text-slate-600 truncate max-w-[160px]">{v.release_notes}</p>}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`text-[10px] px-1.5 py-0.5 rounded border font-semibold ${badge?.className}`}>{badge?.label}</span>
                  {v.status === 'DRAFT' && (
                    <button
                      onClick={() => publishMutation.mutate(v.id)}
                      disabled={publishMutation.isPending}
                      title="Publish"
                      className="opacity-0 group-hover:opacity-100 p-1 rounded-lg text-emerald-400 hover:bg-emerald-400/10 transition-all"
                    >
                      {publishMutation.isPending ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ArrowUpCircle className="h-3.5 w-3.5" />}
                    </button>
                  )}
                  {v.status === 'PUBLISHED' && (
                    <button
                      onClick={() => yankMutation.mutate(v.id)}
                      disabled={yankMutation.isPending}
                      title="Yank"
                      className="opacity-0 group-hover:opacity-100 p-1 rounded-lg text-red-400 hover:bg-red-400/10 transition-all"
                    >
                      {yankMutation.isPending ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <AlertTriangle className="h-3.5 w-3.5" />}
                    </button>
                  )}
                </div>
              </motion.div>
            );
          })
        )}
      </div>

      {versionModalOpen && (
        <CreateVersionModal open={versionModalOpen} onOpenChange={setVersionModalOpen} product={product} />
      )}
    </motion.div>
  );
};

// ── Product Card ───────────────────────────────────────────────────────────

interface ProductCardProps {
  product: Product;
  selected: boolean;
  onClick: () => void;
  index: number;
}

const ProductCard: React.FC<ProductCardProps> = ({ product, selected, onClick, index }) => {
  const typeStyle = TYPE_STYLE[product.product_type] ?? TYPE_STYLE.OTHER;
  const versionBadge = product.current_version ? VERSION_BADGE[product.current_version.status] : null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
      onClick={onClick}
      className={`group cursor-pointer rounded-2xl border transition-all duration-200 p-4 ${
        selected
          ? 'border-amber-500/30 bg-[#111821] shadow-[0_0_0_1px_rgba(245,158,11,0.1),0_4px_24px_rgba(0,0,0,0.4)]'
          : 'border-slate-900/60 bg-[#111821] hover:border-slate-800/60 shadow-neu-raised hover:shadow-neu-raised-lg'
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-2">
            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-md border ${typeStyle.bg} ${typeStyle.text} ${typeStyle.border}`}>
              {product.product_type}
            </span>
            {product.category && (
              <span className="text-[10px] text-slate-600">{product.category.name}</span>
            )}
          </div>
          <h3 className="font-bold text-slate-100 text-sm truncate">{product.name}</h3>
          <p className="text-[10px] font-mono text-slate-600 mt-0.5">{product.slug}</p>
          {product.description && (
            <p className="text-xs text-slate-500 mt-1.5 line-clamp-2">{product.description}</p>
          )}
        </div>
        <ChevronRight className={`h-4 w-4 flex-shrink-0 mt-1 transition-all ${selected ? 'text-amber-500 rotate-90' : 'text-slate-700 group-hover:text-slate-500'}`} />
      </div>

      <div className="mt-3 pt-3 border-t border-slate-900/60 flex items-center justify-between">
        {product.current_version ? (
          <div className="flex items-center gap-2">
            <GitBranch className="h-3 w-3 text-slate-600" />
            <span className="text-[10px] font-mono text-slate-400">v{product.current_version.version}</span>
            {versionBadge && (
              <span className={`text-[10px] px-1.5 py-0.5 rounded border font-semibold ${versionBadge.className}`}>
                {versionBadge.label}
              </span>
            )}
          </div>
        ) : (
          <span className="text-[10px] text-slate-700 italic">No versions</span>
        )}
        <div className={`flex items-center gap-1.5 text-[10px] font-semibold ${product.is_active ? 'text-emerald-400' : 'text-slate-600'}`}>
          {product.is_active ? <CheckCircle2 className="h-3 w-3" /> : <XCircle className="h-3 w-3" />}
          {product.is_active ? 'Active' : 'Inactive'}
        </div>
      </div>
    </motion.div>
  );
};

// ── Stats Bar ──────────────────────────────────────────────────────────────

const StatsBar: React.FC<{ products: Product[] }> = ({ products }) => {
  const total   = products.length;
  const active  = products.filter(p => p.is_active).length;
  const hasVer  = products.filter(p => p.current_version).length;
  const published = products.filter(p => p.current_version?.status === 'PUBLISHED').length;

  const stats = [
    { label: 'Total Products',    value: total,     icon: <Package className="h-4 w-4 text-amber-500" />,   color: 'text-amber-400' },
    { label: 'Active',            value: active,    icon: <Activity className="h-4 w-4 text-emerald-500" />, color: 'text-emerald-400' },
    { label: 'Versioned',         value: hasVer,    icon: <GitBranch className="h-4 w-4 text-blue-500" />,  color: 'text-blue-400' },
    { label: 'Published Releases',value: published, icon: <Shield className="h-4 w-4 text-violet-500" />,   color: 'text-violet-400' },
  ];

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
      {stats.map((s, i) => (
        <motion.div key={i} initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}
          className="rounded-2xl border border-slate-900/60 bg-[#111821] shadow-neu-raised px-4 py-3 flex items-center gap-3">
          <div className="p-2 rounded-xl bg-[#0B0F14] border border-slate-900/40 shadow-neu-inset">{s.icon}</div>
          <div>
            <p className={`text-xl font-black ${s.color}`}>{s.value}</p>
            <p className="text-[10px] text-slate-500 font-medium">{s.label}</p>
          </div>
        </motion.div>
      ))}
    </div>
  );
};

// ── Main Page ──────────────────────────────────────────────────────────────

export const ProductsPage: React.FC = () => {
  const qc = useQueryClient();
  const [createOpen, setCreateOpen] = useState(false);
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null);
  const [search, setSearch] = useState('');
  const [filterType, setFilterType] = useState('');

  const { data: products = [], isLoading, refetch } = useQuery({
    queryKey: ['products'],
    queryFn: productService.listProducts,
  });

  const { data: categories = [] } = useQuery({
    queryKey: ['product-categories'],
    queryFn: productService.listCategories,
  });

  const filtered = products.filter(p => {
    const matchSearch = !search || p.name.toLowerCase().includes(search.toLowerCase()) || p.slug.includes(search.toLowerCase());
    const matchType   = !filterType || p.product_type === filterType;
    return matchSearch && matchType;
  });

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Page Header */}
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between gap-4 flex-wrap">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/20 shadow-neu-inset">
            <Package className="h-5 w-5 text-amber-500" />
          </div>
          <div>
            <h1 className="text-2xl font-black text-slate-100 tracking-tight leading-none">Product Registry</h1>
            <p className="text-slate-500 text-xs mt-1">Manage platform products, versions, and tenant assignments</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="sm" onClick={() => refetch()} className="text-slate-400 hover:text-slate-200 border border-slate-800/60 gap-1.5">
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </Button>
          <Button size="sm" onClick={() => setCreateOpen(true)}
            className="bg-amber-500 hover:bg-amber-400 text-black font-bold gap-1.5 shadow-[0_0_20px_rgba(245,158,11,0.25)]">
            <Plus className="h-4 w-4" /> New Product
          </Button>
        </div>
      </motion.div>

      {/* Stats */}
      {products.length > 0 && <StatsBar products={products} />}

      {/* Filters */}
      <div className="flex items-center gap-3 flex-wrap">
        <input
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="Search products..."
          className="flex-1 min-w-[200px] max-w-xs rounded-xl bg-[#111821] border border-slate-800/60 px-3 py-2 text-sm text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-amber-500/40 focus:ring-1 focus:ring-amber-500/20 transition-all shadow-neu-inset"
        />
        <select
          value={filterType}
          onChange={e => setFilterType(e.target.value)}
          className="rounded-xl bg-[#111821] border border-slate-800/60 px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-amber-500/40 shadow-neu-inset transition-all"
        >
          <option value="">All Types</option>
          {PRODUCT_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
        </select>
        {(search || filterType) && (
          <button onClick={() => { setSearch(''); setFilterType(''); }} className="text-xs text-slate-500 hover:text-slate-300 transition-colors">
            Clear filters
          </button>
        )}
        <span className="text-xs text-slate-600 ml-auto">{filtered.length} product{filtered.length !== 1 ? 's' : ''}</span>
      </div>

      {/* Main Content: Grid + Detail Panel */}
      <div className="flex gap-5">
        {/* Product Grid */}
        <div className={`flex-1 min-w-0 ${selectedProduct ? 'max-w-lg' : ''}`}>
          {isLoading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {[1,2,3,4].map(i => <Skeleton key={i} className="h-36 rounded-2xl" />)}
            </div>
          ) : filtered.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-800/60 bg-[#111821]/50 py-24 text-center">
              <Package className="h-10 w-10 mx-auto mb-3 text-slate-700" />
              <p className="text-slate-500 font-medium">
                {products.length === 0 ? 'No products yet' : 'No products match your filters'}
              </p>
              {products.length === 0 && (
                <button onClick={() => setCreateOpen(true)} className="text-sm text-amber-500 hover:text-amber-400 mt-2 transition-colors">
                  Create your first product →
                </button>
              )}
            </div>
          ) : (
            <div className={`grid gap-4 ${selectedProduct ? 'grid-cols-1' : 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3'}`}>
              {filtered.map((p, i) => (
                <ProductCard
                  key={p.id}
                  product={p}
                  selected={selectedProduct?.id === p.id}
                  onClick={() => setSelectedProduct(selectedProduct?.id === p.id ? null : p)}
                  index={i}
                />
              ))}
            </div>
          )}
        </div>

        {/* Detail Panel */}
        <AnimatePresence>
          {selectedProduct && (
            <div className="w-[380px] flex-shrink-0">
              <ProductDetailPanel
                product={selectedProduct}
                onClose={() => setSelectedProduct(null)}
              />
            </div>
          )}
        </AnimatePresence>
      </div>

      {/* Modals */}
      <AnimatePresence>
        {createOpen && (
          <CreateProductModal open={createOpen} onOpenChange={setCreateOpen} categories={categories} />
        )}
      </AnimatePresence>
    </div>
  );
};
