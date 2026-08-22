import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { securityService } from '@/services/platformService';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { toast } from 'sonner';

export const IncidentDetailModal: React.FC<{ open: boolean; onOpenChange: (o: boolean) => void; incidentId: string | null }> = ({ open, onOpenChange, incidentId }) => {
  const qc = useQueryClient();
  const [noteContent, setNoteContent] = useState('');

  const { data: incident, isLoading } = useQuery({
    queryKey: ['incident', incidentId],
    queryFn: () => securityService.getIncident(incidentId!),
    enabled: !!incidentId && open
  });

  const noteMutation = useMutation({
    mutationFn: () => securityService.addNote(incidentId!, noteContent),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['incident', incidentId] });
      setNoteContent('');
      toast.success('Note added');
    }
  });

  const resolveMutation = useMutation({
    mutationFn: () => securityService.resolveIncident(incidentId!),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['incidents'] });
      qc.invalidateQueries({ queryKey: ['incident', incidentId] });
      toast.success('Incident resolved');
      onOpenChange(false);
    }
  });

  if (!incidentId) return null;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[600px] bg-slate-900 border-slate-800 text-slate-100 max-h-[80vh] flex flex-col">
        <DialogHeader>
          <DialogTitle>Incident Investigation</DialogTitle>
          <DialogDescription className="text-slate-400">
            {isLoading ? 'Loading...' : incident?.title}
          </DialogDescription>
        </DialogHeader>

        {!isLoading && incident && (
          <div className="flex-1 overflow-y-auto space-y-4 py-4 pr-2">
            <div className="grid grid-cols-2 gap-4 text-sm bg-slate-800/50 p-3 rounded-lg">
              <div><span className="text-slate-500">Severity:</span> {incident.severity}</div>
              <div><span className="text-slate-500">Status:</span> {incident.status}</div>
              <div className="col-span-2"><span className="text-slate-500">Description:</span> {incident.description}</div>
            </div>

            <div>
              <h3 className="text-sm font-semibold text-slate-300 mb-2">Investigation Notes</h3>
              <div className="space-y-3 mb-4">
                {incident.notes?.length === 0 && <p className="text-xs text-slate-500">No notes yet.</p>}
                {incident.notes?.map(note => (
                  <div key={note.id} className="bg-slate-800 p-3 rounded text-sm">
                    <p className="text-slate-200">{note.content}</p>
                    <div className="text-xs text-slate-500 mt-2 flex justify-between">
                      <span>{note.author_email}</span>
                      <span>{new Date(note.created_at).toLocaleString()}</span>
                    </div>
                  </div>
                ))}
              </div>

              <div className="flex gap-2">
                <Input 
                  value={noteContent} 
                  onChange={e => setNoteContent(e.target.value)} 
                  placeholder="Add a note..." 
                  className="bg-slate-800 border-slate-700"
                />
                <Button onClick={() => noteMutation.mutate()} disabled={!noteContent || noteMutation.isPending}>Add Note</Button>
              </div>
            </div>
          </div>
        )}

        <DialogFooter className="mt-4 pt-4 border-t border-slate-800">
          <Button type="button" variant="outline" onClick={() => onOpenChange(false)} className="border-slate-700 text-slate-300 hover:bg-slate-800">Close</Button>
          {incident?.status !== 'RESOLVED' && (
            <Button variant="default" className="bg-emerald-600 hover:bg-emerald-700" onClick={() => resolveMutation.mutate()} disabled={resolveMutation.isPending}>
              Mark as Resolved
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};
