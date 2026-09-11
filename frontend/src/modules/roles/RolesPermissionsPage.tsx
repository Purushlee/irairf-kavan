
import React from 'react';
import { motion } from 'framer-motion';
import { Lock } from 'lucide-react';

const ROLES = [
  {
    name: 'SUPER_ADMIN',
    label: 'Super Administrator',
    color: 'border-amber-500/30 bg-amber-500/5',
    badge: 'text-amber-400',
    description: 'Full platform access. Manages all tenants, users, and platform settings.',
    permissions: ['tenants.*', 'users.*', 'security.*', 'audit.*', 'settings.*', 'roles.*'],
  },
  {
    name: 'TENANT_ADMIN',
    label: 'Tenant Administrator',
    color: 'border-blue-500/30 bg-blue-500/5',
    badge: 'text-blue-400',
    description: 'Full access within their own tenant. Cannot access other tenants.',
    permissions: ['users.manage', 'devices.manage', 'policies.manage', 'security.view', 'audit.view'],
  },
  {
    name: 'SECURITY_ANALYST',
    label: 'Security Analyst',
    color: 'border-emerald-500/30 bg-emerald-500/5',
    badge: 'text-emerald-400',
    description: 'Read and respond to security events and incidents within their tenant.',
    permissions: ['security.view', 'security.respond', 'devices.view', 'audit.view', 'incidents.manage'],
  },
  {
    name: 'DEVELOPER',
    label: 'Developer',
    color: 'border-purple-500/30 bg-purple-500/5',
    badge: 'text-purple-400',
    description: 'API access and development tools within their tenant.',
    permissions: ['api_keys.manage', 'devices.view', 'audit.view (own)'],
  },
  {
    name: 'END_USER',
    label: 'End User',
    color: 'border-slate-700 bg-slate-800/30',
    badge: 'text-slate-400',
    description: 'Standard user access. Can manage own profile and sessions.',
    permissions: ['profile.manage', 'sessions.view (own)', 'mfa.manage'],
  },
];

export const RolesPermissionsPage: React.FC = () => (
  <div className="px-6 py-8 max-w-5xl mx-auto">
    <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="mb-6 flex items-center gap-3">
      <Lock className="h-6 w-6 text-amber-400" />
      <div>
        <h1 className="text-xl font-bold text-slate-100">Roles & Permissions</h1>
        <p className="text-slate-500 text-xs">KAVAN enterprise role-based access control</p>
      </div>
    </motion.div>

    <div className="space-y-4">
      {ROLES.map((role, i) => (
        <motion.div
          key={role.name}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: i * 0.05 }}
          className={`rounded-xl border p-5 ${role.color}`}
        >
          <div className="flex items-start justify-between mb-3">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <span className={`font-mono text-sm font-bold ${role.badge}`}>{role.name}</span>
              </div>
              <p className="text-sm text-slate-300 font-medium">{role.label}</p>
              <p className="text-xs text-slate-500 mt-0.5">{role.description}</p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            {role.permissions.map(p => (
              <span key={p} className="text-xs font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                {p}
              </span>
            ))}
          </div>
        </motion.div>
      ))}
    </div>
  </div>
);
