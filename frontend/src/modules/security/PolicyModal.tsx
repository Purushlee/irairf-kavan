import React, { useState, useEffect } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { securityService } from '@/services/platformService';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { toast } from 'sonner';

interface PolicyModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export const PolicyModal: React.FC<PolicyModalProps> = ({ open, onOpenChange }) => {
  const qc = useQueryClient();
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [policyType, setPolicyType] = useState('ACCESS');
  const [conditions, setConditions] = useState('{"time_window": "09:00-17:00"}');

  const mutation = useMutation({
    mutationFn: (payload: any) => securityService.createPolicy(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['policies'] });
      toast.success('Policy created successfully');
      onOpenChange(false);
    },
    onError: (err: any) => {
      toast.error('Failed to create policy: ' + (err.response?.data?.detail || err.message));
    }
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    let parsedConditions = {};
    try {
      parsedConditions = JSON.parse(conditions);
    } catch (e) {
      toast.error('Conditions must be valid JSON');
      return;
    }
    mutation.mutate({ name, description, policy_type: policyType, conditions: parsedConditions });
  };

  useEffect(() => {
    if (open) {
      setName('');
      setDescription('');
      setPolicyType('ACCESS');
      setConditions('{\n  "time_window": "09:00-17:00"\n}');
    }
  }, [open]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[500px] bg-slate-900 border-slate-800 text-slate-100">
        <DialogHeader>
          <DialogTitle>New Security Policy</DialogTitle>
          <DialogDescription className="text-slate-400">
            Define Zero Trust rules for access control and device trust.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4 py-4">
          <div className="space-y-2">
            <Label htmlFor="name" className="text-slate-300">Policy Name</Label>
            <Input id="name" required value={name} onChange={e => setName(e.target.value)} className="bg-slate-800 border-slate-700" placeholder="e.g. Block Legacy Authentication" />
          </div>
          <div className="space-y-2">
            <Label htmlFor="description" className="text-slate-300">Description</Label>
            <Input id="description" value={description} onChange={e => setDescription(e.target.value)} className="bg-slate-800 border-slate-700" />
          </div>
          <div className="space-y-2">
            <Label htmlFor="type" className="text-slate-300">Policy Type</Label>
            <select id="type" value={policyType} onChange={e => setPolicyType(e.target.value)} className="flex h-10 w-full rounded-md border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100">
              <option value="ACCESS">Access Control</option>
              <option value="SESSION">Session Management</option>
              <option value="MFA">MFA Requirement</option>
              <option value="IP_ALLOWLIST">IP Allowlist</option>
              <option value="DEVICE_TRUST">Device Trust</option>
              <option value="RATE_LIMIT">Rate Limiting</option>
            </select>
          </div>
          <div className="space-y-2">
            <Label htmlFor="conditions" className="text-slate-300">Conditions (JSON)</Label>
            <textarea 
              id="conditions" 
              required 
              value={conditions} 
              onChange={e => setConditions(e.target.value)} 
              className="flex min-h-[120px] w-full rounded-md border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 font-mono"
            />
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
