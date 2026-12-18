/**
 * Role-based navigation configuration for UDAAN Stage 2.
 *
 * Authorization is enforced on the backend via JWT + RBAC, and the frontend
 * uses the authenticated user's verified role to render relevant routes.
 */

export const ROLES = {
  donor: {
    id: 'donor',
    label: 'Donor',
    subtitle: 'Asset Provider',
    defaultPath: '/donor',
    description: 'List unused productive equipment, upload photos, and track claims.',
  },
  ngo: {
    id: 'ngo',
    label: 'NGO Partner',
    subtitle: 'Field Implementer',
    defaultPath: '/ngo',
    description: 'Manage beneficiaries, claim assets, and record livelihood impact.',
  },
  admin: {
    id: 'admin',
    label: 'Platform Admin',
    subtitle: 'Governance & Impact',
    defaultPath: '/admin',
    description: 'Verify NGOs, review asset listings, and approve or reject claims.',
  },
};

export const ROLE_NAV_ITEMS = {
  donor: [
    { label: 'Donor Overview', path: '/donor', icon: 'LayoutDashboard' },
    { label: 'Asset Bank', path: '/assets', icon: 'Package' },
    { label: 'Claims on My Assets', path: '/claims', icon: 'ClipboardCheck' },
    { label: 'Impact Outcomes', path: '/impact', icon: 'TrendingUp' },
  ],
  ngo: [
    { label: 'NGO Overview', path: '/ngo', icon: 'LayoutDashboard' },
    { label: 'Browse Assets', path: '/assets', icon: 'Package' },
    { label: 'Beneficiaries', path: '/beneficiaries', icon: 'Users' },
    { label: 'Claims Tracker', path: '/claims', icon: 'ClipboardCheck' },
    { label: 'Impact Reporting', path: '/impact', icon: 'TrendingUp' },
  ],
  admin: [
    { label: 'Admin Overview', path: '/admin', icon: 'LayoutDashboard' },
    { label: 'Asset Bank', path: '/assets', icon: 'Package' },
    { label: 'Beneficiaries', path: '/beneficiaries', icon: 'Users' },
    { label: 'Claims & Approvals', path: '/claims', icon: 'ClipboardCheck' },
    { label: 'Impact Ledger', path: '/impact', icon: 'TrendingUp' },
  ],
};
