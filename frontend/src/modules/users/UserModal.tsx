import React, { useState, useEffect } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { userService, tenantService } from '@/services/platformService';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { toast } from 'sonner';
import { useAppSelector } from '@/hooks/redux';
import { selectCurrentUser } from '@/store/authSlice';

interface UserModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export const UserModal: React.FC<UserModalProps> = ({ open, onOpenChange }) => {
  const qc = useQueryClient();
  const currentUser = useAppSelector(selectCurrentUser);
  const isSuperAdmin = currentUser?.role === 'SUPER_ADMIN';

  const { data: tenants } = useQuery({ 
    queryKey: ['tenants'], 
    queryFn: tenantService.list,
    enabled: isSuperAdmin && open
  });

  const [email, setEmail] = useState('');
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [role, setRole] = useState('END_USER');
  const [password, setPassword] = useState('');
  const [tenantId, setTenantId] = useState('');

  const mutation = useMutation({
    mutationFn: (payload: any) => userService.create(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['users'] });
      toast.success('User created successfully');
      onOpenChange(false);
    },
    onError: (err: any) => {
      toast.error('Failed to create user: ' + (err.response?.data?.detail || JSON.stringify(err.response?.data || err.message)));
    }
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const payload: any = {
      email,
      first_name: firstName,
      last_name: lastName,
      role,
      password,
    };
    if (isSuperAdmin && tenantId) {
      payload.tenant_id = tenantId;
    }
    mutation.mutate(payload);
  };

  useEffect(() => {
    if (open) {
      setEmail('');
      setFirstName('');
      setLastName('');
      setRole('END_USER');
      setPassword('');
      setTenantId('');
    }
  }, [open]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[425px] bg-slate-900 border-slate-800 text-slate-100">
        <DialogHeader>
          <DialogTitle>New User</DialogTitle>
          <DialogDescription className="text-slate-400">
            Create a new user account.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4 py-4">
          <div className="space-y-2">
            <Label htmlFor="email" className="text-slate-300">Email Address</Label>
            <Input 
              id="email" type="email" required value={email} onChange={e => setEmail(e.target.value)}
              className="bg-slate-800 border-slate-700" placeholder="user@example.com"
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="firstName" className="text-slate-300">First Name</Label>
              <Input id="firstName" required value={firstName} onChange={e => setFirstName(e.target.value)} className="bg-slate-800 border-slate-700" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="lastName" className="text-slate-300">Last Name</Label>
              <Input id="lastName" value={lastName} onChange={e => setLastName(e.target.value)} className="bg-slate-800 border-slate-700" />
            </div>
          </div>
          <div className="space-y-2">
            <Label htmlFor="role" className="text-slate-300">Role</Label>
            <select id="role" value={role} onChange={e => setRole(e.target.value)} className="flex h-10 w-full rounded-md border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100">
              <option value="END_USER">End User</option>
              <option value="DEVELOPER">Developer</option>
              <option value="SECURITY_ANALYST">Security Analyst</option>
              <option value="TENANT_ADMIN">Tenant Admin</option>
              {isSuperAdmin && <option value="SUPER_ADMIN">Super Admin</option>}
            </select>
          </div>
          {isSuperAdmin && (
            <div className="space-y-2">
              <Label htmlFor="tenant" className="text-slate-300">Tenant (Optional)</Label>
              <select id="tenant" value={tenantId} onChange={e => setTenantId(e.target.value)} className="flex h-10 w-full rounded-md border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100">
                <option value="">-- No Tenant (Global Admin) --</option>
                {tenants?.map(t => (
                  <option key={t.id} value={t.id}>{t.name}</option>
                ))}
              </select>
            </div>
          )}
          <div className="space-y-2">
            <Label htmlFor="password" className="text-slate-300">Temporary Password</Label>
            <Input id="password" type="password" required value={password} onChange={e => setPassword(e.target.value)} className="bg-slate-800 border-slate-700" />
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)} className="border-slate-700 text-slate-300 hover:bg-slate-800">Cancel</Button>
            <Button type="submit" disabled={mutation.isPending}>{mutation.isPending ? 'Saving...' : 'Save'}</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};
