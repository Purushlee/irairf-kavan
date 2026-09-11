import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Settings, Building, ShieldCheck, Clock, Globe, Bell, Key } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

const TABS = [
  { id: 'org',       label: 'Organization',   icon: <Building className="h-4 w-4" /> },
  { id: 'security',  label: 'Security',        icon: <ShieldCheck className="h-4 w-4" /> },
  { id: 'sessions',  label: 'Sessions',        icon: <Clock className="h-4 w-4" /> },
  { id: 'ip',        label: 'IP Allowlist',    icon: <Globe className="h-4 w-4" /> },
  { id: 'notify',    label: 'Notifications',   icon: <Bell className="h-4 w-4" /> },
  { id: 'apikeys',   label: 'API Keys',        icon: <Key className="h-4 w-4" /> },
];

export const SettingsPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState('org');

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center gap-3">
        <Settings className="h-6 w-6 text-amber-500" />
        <div>
          <h1 className="text-2xl font-black text-slate-100 tracking-tight leading-none">Platform Settings</h1>
          <p className="text-slate-500 text-xs mt-1">Configure security, sessions, and platform behavior</p>
        </div>
      </motion.div>

      <div className="flex flex-col md:flex-row gap-6">
        {/* Tab list */}
        <div className="w-full md:w-48 flex-shrink-0">
          <nav className="flex md:flex-col gap-1 overflow-x-auto pb-2 md:pb-0">
            {TABS.map(tab => (
              <button key={tab.id} onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2.5 px-4 py-2.5 rounded-xl text-xs font-bold uppercase tracking-wider transition-all duration-200 border ${
                  activeTab === tab.id
                    ? 'bg-[#0B0F14] text-amber-500 border-amber-500/20 shadow-neu-inset'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-[#111821] hover:shadow-neu-button border-transparent'
                }`}>
                {tab.icon}{tab.label}
              </button>
            ))}
          </nav>
        </div>

        {/* Tab content */}
        <div className="flex-1 rounded-2xl border border-slate-900/60 p-6 bg-[#111821] shadow-neu-raised">
          <motion.div key={activeTab} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.15 }}>
            {activeTab === 'org' && (
              <div className="space-y-5">
                <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-widest">Organization Settings</h2>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="space-y-1.5"><Label htmlFor="org-name" className="text-xs font-semibold text-slate-400">Organization Name</Label><Input id="org-name" placeholder="KAVAN Technologies" /></div>
                  <div className="space-y-1.5"><Label htmlFor="org-tz" className="text-xs font-semibold text-slate-400">Timezone</Label><Input id="org-tz" placeholder="UTC" /></div>
                  <div className="space-y-1.5"><Label htmlFor="org-email" className="text-xs font-semibold text-slate-400">Contact Email</Label><Input id="org-email" type="email" placeholder="admin@company.com" /></div>
                  <div className="space-y-1.5"><Label htmlFor="org-logo" className="text-xs font-semibold text-slate-400">Logo URL</Label><Input id="org-logo" placeholder="https://..." /></div>
                </div>
                <Button size="sm">Save Changes</Button>
              </div>
            )}
            {activeTab === 'security' && (
              <div className="space-y-5">
                <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-widest">Security Policy</h2>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="space-y-1.5"><Label htmlFor="pw-min" className="text-xs font-semibold text-slate-400">Min Password Length</Label><Input id="pw-min" type="number" defaultValue={8} /></div>
                  <div className="space-y-1.5"><Label htmlFor="pw-exp" className="text-xs font-semibold text-slate-400">Password Expiry (days)</Label><Input id="pw-exp" type="number" defaultValue={0} /></div>
                  <div className="space-y-1.5"><Label className="text-xs font-semibold text-slate-400">MFA Required</Label>
                    <div className="mt-2.5 flex gap-4">
                      {['Required','Optional','Disabled'].map(o => (
                        <label key={o} className="flex items-center gap-1.5 text-xs font-bold text-slate-400 cursor-pointer">
                          <input type="radio" name="mfa" className="accent-amber-500" />{o}
                        </label>
                      ))}
                    </div>
                  </div>
                </div>
                <Button size="sm">Save Changes</Button>
              </div>
            )}
            {activeTab === 'sessions' && (
              <div className="space-y-5">
                <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-widest">Session Policy</h2>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="space-y-1.5"><Label htmlFor="sess-timeout" className="text-xs font-semibold text-slate-400">Session Timeout (seconds)</Label><Input id="sess-timeout" type="number" defaultValue={3600} /></div>
                  <div className="space-y-1.5"><Label htmlFor="sess-max" className="text-xs font-semibold text-slate-400">Max Concurrent Sessions</Label><Input id="sess-max" type="number" defaultValue={5} /></div>
                </div>
                <Button size="sm">Save Changes</Button>
              </div>
            )}
            {activeTab === 'ip' && (
              <div className="space-y-5">
                <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-widest">IP Allowlist</h2>
                <p className="text-xs text-slate-500 leading-relaxed">Define CIDR ranges that are allowed to access the platform. Leave empty to allow all.</p>
                <div className="max-w-md">
                  <Input placeholder="e.g. 192.168.1.0/24, 10.0.0.0/8" className="font-mono" />
                </div>
                <Button size="sm">Save Changes</Button>
              </div>
            )}
            {activeTab === 'notify' && (
              <div className="space-y-5">
                <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-widest">Notification Settings</h2>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="space-y-1.5"><Label htmlFor="alert-email" className="text-xs font-semibold text-slate-400">Alert Recipients (comma-separated)</Label><Input id="alert-email" placeholder="security@company.com" /></div>
                  <div className="space-y-1.5"><Label htmlFor="webhook" className="text-xs font-semibold text-slate-400">Webhook URL (optional)</Label><Input id="webhook" placeholder="https://hooks.slack.com/..." /></div>
                </div>
                <Button size="sm">Save Changes</Button>
              </div>
            )}
            {activeTab === 'apikeys' && (
              <div className="space-y-5">
                <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-widest">API Keys</h2>
                <p className="text-xs text-slate-500 leading-relaxed">Create API keys for programmatic access and external integrations.</p>
                <div className="rounded-2xl border border-slate-900/60 bg-[#0B0F14] p-4 text-xs font-semibold text-slate-500 text-center shadow-neu-inset">
                  No API keys created yet.
                </div>
                <Button size="sm" className="gap-2"><Key className="h-3.5 w-3.5" /> Create API Key</Button>
              </div>
            )}
          </motion.div>
        </div>
      </div>
    </div>
  );
};
