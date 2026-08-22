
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
    <div className="px-6 py-8 max-w-5xl mx-auto">
      <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center gap-3 mb-8">
        <Settings className="h-6 w-6 text-slate-400" />
        <div>
          <h1 className="text-xl font-bold text-slate-100">Platform Settings</h1>
          <p className="text-slate-500 text-xs">Configure security, sessions, and platform behavior</p>
        </div>
      </motion.div>

      <div className="flex gap-6">
        {/* Tab list */}
        <div className="w-44 flex-shrink-0">
          <nav className="space-y-1">
            {TABS.map(tab => (
              <button key={tab.id} onClick={() => setActiveTab(tab.id)}
                className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition-colors ${
                  activeTab === tab.id
                    ? 'bg-primary/10 text-primary font-medium'
                    : 'text-slate-500 hover:text-slate-300 hover:bg-slate-800/50'
                }`}>
                {tab.icon}{tab.label}
              </button>
            ))}
          </nav>
        </div>

        {/* Tab content */}
        <div className="flex-1 rounded-xl border border-slate-800 p-6 bg-slate-900/40">
          <motion.div key={activeTab} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }}>
            {activeTab === 'org' && (
              <div className="space-y-5">
                <h2 className="text-base font-semibold text-slate-200">Organization Settings</h2>
                <div className="grid grid-cols-2 gap-4">
                  <div><Label htmlFor="org-name">Organization Name</Label><Input id="org-name" placeholder="KAVAN Technologies" className="mt-1 bg-slate-800 border-slate-700" /></div>
                  <div><Label htmlFor="org-tz">Timezone</Label><Input id="org-tz" placeholder="UTC" className="mt-1 bg-slate-800 border-slate-700" /></div>
                  <div><Label htmlFor="org-email">Contact Email</Label><Input id="org-email" type="email" placeholder="admin@company.com" className="mt-1 bg-slate-800 border-slate-700" /></div>
                  <div><Label htmlFor="org-logo">Logo URL</Label><Input id="org-logo" placeholder="https://..." className="mt-1 bg-slate-800 border-slate-700" /></div>
                </div>
                <Button size="sm">Save Changes</Button>
              </div>
            )}
            {activeTab === 'security' && (
              <div className="space-y-5">
                <h2 className="text-base font-semibold text-slate-200">Security Policy</h2>
                <div className="grid grid-cols-2 gap-4">
                  <div><Label htmlFor="pw-min">Min Password Length</Label><Input id="pw-min" type="number" defaultValue={8} className="mt-1 bg-slate-800 border-slate-700" /></div>
                  <div><Label htmlFor="pw-exp">Password Expiry (days)</Label><Input id="pw-exp" type="number" defaultValue={0} className="mt-1 bg-slate-800 border-slate-700" /></div>
                  <div><Label>MFA Required</Label>
                    <div className="mt-2 flex gap-3">
                      {['Required','Optional','Disabled'].map(o => (
                        <label key={o} className="flex items-center gap-1.5 text-sm text-slate-400 cursor-pointer">
                          <input type="radio" name="mfa" className="accent-primary" />{o}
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
                <h2 className="text-base font-semibold text-slate-200">Session Policy</h2>
                <div className="grid grid-cols-2 gap-4">
                  <div><Label htmlFor="sess-timeout">Session Timeout (seconds)</Label><Input id="sess-timeout" type="number" defaultValue={3600} className="mt-1 bg-slate-800 border-slate-700" /></div>
                  <div><Label htmlFor="sess-max">Max Concurrent Sessions</Label><Input id="sess-max" type="number" defaultValue={5} className="mt-1 bg-slate-800 border-slate-700" /></div>
                </div>
                <Button size="sm">Save Changes</Button>
              </div>
            )}
            {activeTab === 'ip' && (
              <div className="space-y-5">
                <h2 className="text-base font-semibold text-slate-200">IP Allowlist</h2>
                <p className="text-sm text-slate-500">Define CIDR ranges that are allowed to access the platform. Leave empty to allow all.</p>
                <Input placeholder="e.g. 192.168.1.0/24, 10.0.0.0/8" className="bg-slate-800 border-slate-700 font-mono text-sm" />
                <Button size="sm">Save Changes</Button>
              </div>
            )}
            {activeTab === 'notify' && (
              <div className="space-y-5">
                <h2 className="text-base font-semibold text-slate-200">Notification Settings</h2>
                <div className="space-y-3">
                  <div><Label htmlFor="alert-email">Alert Recipients (comma-separated)</Label><Input id="alert-email" placeholder="security@company.com" className="mt-1 bg-slate-800 border-slate-700" /></div>
                  <div><Label htmlFor="webhook">Webhook URL (optional)</Label><Input id="webhook" placeholder="https://hooks.slack.com/..." className="mt-1 bg-slate-800 border-slate-700" /></div>
                </div>
                <Button size="sm">Save Changes</Button>
              </div>
            )}
            {activeTab === 'apikeys' && (
              <div className="space-y-5">
                <h2 className="text-base font-semibold text-slate-200">API Keys</h2>
                <p className="text-sm text-slate-500">Create API keys for programmatic access and integrations.</p>
                <div className="rounded-lg border border-slate-700 p-4 text-sm text-slate-400 text-center">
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
