import React, { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { tenantService } from '@/services/platformService';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { toast } from 'sonner';

interface TenantModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  tenant?: any; // If provided, edit mode. If null, create mode.
}

export const TenantModal: React.FC<TenantModalProps> = ({ open, onOpenChange, tenant }) => {
  const qc = useQueryClient();
  const [name, setName] = useState(tenant?.name || '');
  const [plan, setPlan] = useState(tenant?.plan || 'FREE');
  const [maxUsers, setMaxUsers] = useState(tenant?.max_users || 10);

  const isEdit = !!tenant;

  const mutation = useMutation({
    mutationFn: (payload: any) => isEdit ? tenantService.update(tenant.id, payload) : tenantService.create(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['tenants'] });
      toast.success(isEdit ? 'Tenant updated' : 'Tenant created');
      onOpenChange(false);
    },
    onError: (err: any) => {
      toast.error('Operation failed: ' + (err.response?.data?.detail || err.message));
    }
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    mutation.mutate({ name, plan, max_users: maxUsers });
  };

  // Reset form when opened with a different tenant
  React.useEffect(() => {
    if (open) {
      setName(tenant?.name || '');
      setPlan(tenant?.plan || 'FREE');
      setMaxUsers(tenant?.max_users || 10);
    }
  }, [open, tenant]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[425px] bg-slate-900 border-slate-800 text-slate-100">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit Tenant' : 'New Tenant'}</DialogTitle>
          <DialogDescription className="text-slate-400">
            {isEdit ? 'Modify tenant settings.' : 'Create a new organization in the platform.'}
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4 py-4">
          <div className="space-y-2">
            <Label htmlFor="name" className="text-slate-300">Name</Label>
            <Input 
              id="name" 
              value={name} 
              onChange={e => setName(e.target.value)} 
              placeholder="Acme Corp" 
              required 
              className="bg-slate-800 border-slate-700"
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="plan" className="text-slate-300">Plan</Label>
            <select 
              id="plan" 
              value={plan} 
              onChange={e => setPlan(e.target.value)} 
              className="flex h-10 w-full rounded-md border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2 focus:ring-offset-slate-900 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <option value="FREE">Free</option>
              <option value="STARTER">Starter</option>
              <option value="PRO">Professional</option>
              <option value="ENTERPRISE">Enterprise</option>
            </select>
          </div>
          <div className="space-y-2">
            <Label htmlFor="maxUsers" className="text-slate-300">Max Users</Label>
            <Input 
              id="maxUsers" 
              type="number" 
              value={maxUsers} 
              onChange={e => setMaxUsers(parseInt(e.target.value))} 
              min={1} 
              required 
              className="bg-slate-800 border-slate-700"
            />
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)} className="border-slate-700 text-slate-300 hover:bg-slate-800">
              Cancel
            </Button>
            <Button type="submit" disabled={mutation.isPending}>
              {mutation.isPending ? 'Saving...' : 'Save'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};
