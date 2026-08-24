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

  // Admin provisioning fields
  const [adminEmail, setAdminEmail] = useState('');
  const [adminFirstName, setAdminFirstName] = useState('Admin');
  const [adminLastName, setAdminLastName] = useState('User');
  const [mfaRequired, setMfaRequired] = useState(false);

  // Success dialog state
  const [createdInviteLink, setCreatedInviteLink] = useState<string | null>(null);
  const [provisionedEmail, setProvisionedEmail] = useState('');

  const isEdit = !!tenant;

  const mutation = useMutation({
    mutationFn: (payload: any) => isEdit ? tenantService.update(tenant.id, payload) : tenantService.create(payload),
    onSuccess: (data: any) => {
      qc.invalidateQueries({ queryKey: ['tenants'] });
      if (!isEdit && data?.invite_link) {
        setCreatedInviteLink(data.invite_link);
        setProvisionedEmail(data.admin?.email || adminEmail);
      } else {
        toast.success(isEdit ? 'Tenant updated' : 'Tenant created');
        onOpenChange(false);
      }
    },
    onError: (err: any) => {
      toast.error('Operation failed: ' + (err.response?.data?.detail || err.message));
    }
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const payload: any = { name, plan, max_users: maxUsers };
    if (!isEdit) {
      payload.admin_email = adminEmail;
      payload.admin_first_name = adminFirstName;
      payload.admin_last_name = adminLastName;
      payload.mfa_required = mfaRequired;
    }
    mutation.mutate(payload);
  };

  const handleClose = () => {
    setCreatedInviteLink(null);
    setProvisionedEmail('');
    setName('');
    setPlan('FREE');
    setMaxUsers(10);
    setAdminEmail('');
    setAdminFirstName('Admin');
    setAdminLastName('User');
    setMfaRequired(false);
    onOpenChange(false);
  };

  // Reset form when opened
  React.useEffect(() => {
    if (open) {
      setCreatedInviteLink(null);
      setProvisionedEmail('');
      setName(tenant?.name || '');
      setPlan(tenant?.plan || 'FREE');
      setMaxUsers(tenant?.max_users || 10);
      setAdminEmail('');
      setAdminFirstName('Admin');
      setAdminLastName('User');
      setMfaRequired(false);
    }
  }, [open, tenant]);

  if (createdInviteLink) {
    return (
      <Dialog open={open} onOpenChange={handleClose}>
        <DialogContent className="sm:max-w-[450px] bg-slate-900 border-slate-800 text-slate-100">
          <DialogHeader>
            <DialogTitle className="text-emerald-450 flex items-center gap-2">
              Tenant Provisioned Successfully!
            </DialogTitle>
            <DialogDescription className="text-slate-400">
              The organization has been created and the admin user provisioned.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="bg-slate-850 p-4 rounded-lg border border-slate-800 space-y-2">
              <div className="flex justify-between">
                <span className="text-slate-400 text-sm">Tenant:</span>
                <span className="text-slate-200 text-sm font-semibold">{name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400 text-sm">Plan:</span>
                <span className="text-slate-200 text-sm font-semibold">{plan}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400 text-sm">Admin Email:</span>
                <span className="text-slate-200 text-sm font-semibold">{provisionedEmail}</span>
              </div>
            </div>
            <div className="space-y-2">
              <Label className="text-slate-300">Invitation Link</Label>
              <div className="flex gap-2">
                <Input 
                  readOnly 
                  value={createdInviteLink} 
                  className="bg-slate-800 border-slate-700 text-xs font-mono text-slate-300"
                />
                <Button 
                  type="button" 
                  onClick={() => {
                    navigator.clipboard.writeText(createdInviteLink);
                    toast.success('Invitation link copied to clipboard!');
                  }}
                  className="bg-blue-600 hover:bg-blue-500"
                >
                  Copy
                </Button>
              </div>
              <p className="text-xs text-amber-400 mt-1 font-semibold">
                ⚠️ This invitation link will only be displayed once.
              </p>
            </div>
          </div>
          <DialogFooter>
            <Button type="button" onClick={handleClose} className="w-full bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200">
              Done
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    );
  }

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

          {!isEdit && (
            <>
              <div className="border-t border-slate-800 my-4 pt-4 space-y-4">
                <h4 className="text-sm font-semibold text-slate-300">Admin User Scoping</h4>
                <div className="space-y-2">
                  <Label htmlFor="adminEmail" className="text-slate-300">Admin Email</Label>
                  <Input 
                    id="adminEmail" 
                    type="email"
                    value={adminEmail} 
                    onChange={e => setAdminEmail(e.target.value)} 
                    placeholder="admin@organization.com" 
                    required 
                    className="bg-slate-800 border-slate-700"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div className="space-y-2">
                    <Label htmlFor="adminFirstName" className="text-slate-300">First Name</Label>
                    <Input 
                      id="adminFirstName" 
                      value={adminFirstName} 
                      onChange={e => setAdminFirstName(e.target.value)} 
                      placeholder="Admin" 
                      className="bg-slate-800 border-slate-700"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="adminLastName" className="text-slate-300">Last Name</Label>
                    <Input 
                      id="adminLastName" 
                      value={adminLastName} 
                      onChange={e => setAdminLastName(e.target.value)} 
                      placeholder="User" 
                      className="bg-slate-800 border-slate-700"
                    />
                  </div>
                </div>
                <div className="flex items-center gap-2 mt-2">
                  <input 
                    id="mfaRequired" 
                    type="checkbox"
                    checked={mfaRequired} 
                    onChange={e => setMfaRequired(e.target.checked)} 
                    className="rounded border-slate-700 bg-slate-800 text-blue-600 focus:ring-blue-500 focus:ring-offset-slate-900"
                  />
                  <Label htmlFor="mfaRequired" className="text-slate-300 text-sm">Force MFA Enrollment</Label>
                </div>
              </div>
            </>
          )}

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)} className="border-slate-700 text-slate-300 hover:bg-slate-800">
              Cancel
            </Button>
            <Button type="submit" disabled={mutation.isPending}>
              {mutation.isPending ? 'Provisioning...' : 'Provision Tenant'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};
