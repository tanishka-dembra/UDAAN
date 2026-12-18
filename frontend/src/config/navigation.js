/**
 * Role-based navigation configuration for UDAAN.
 *
 * Keeping navigation definitions in one place ensures the sidebar,
 * role switcher, and route guards stay consistent as new pages are added.
 */

export const ROLES = {
  donor: {
    id: 'donor',
    label: 'Donor',
    subtitle: 'Asset Provider',
    defaultPath: '/donor',
    description: 'List unused productive equipment and track livelihood deployments.',
    activePersonaId: 'usr-donor-01',
    activePersonaName: 'Meera Kulkarni · Kulkarni Apparel Studio',
  },
  ngo: {
    id: 'ngo',
    label: 'NGO Partner',
    subtitle: 'Field Implementer',
    defaultPath: '/ngo',
    description: 'Discover available assets, manage beneficiaries, and submit claims.',
    activePersonaId: 'usr-ngo-01',
    activePersonaName: "Ananya Sharma · Saksham Women's Collective",
  },
  admin: {
    id: 'admin',
    label: 'Platform Admin',
    subtitle: 'Governance & Impact',
    defaultPath: '/admin',
    description: 'Verify NGOs, review asset claims, and monitor platform-wide impact.',
    activePersonaId: 'usr-admin-01',
    activePersonaName: 'Vikramaditya Rao · UDAAN Foundation',
  },
};

export const ROLE_NAV_ITEMS = {
  donor: [
    { label: 'Donor Overview', path: '/donor', icon: 'LayoutDashboard' },
    { label: 'My & Bank Assets', path: '/assets', icon: 'Package' },
    { label: 'Asset Claims', path: '/claims', icon: 'ClipboardCheck' },
    { label: 'Impact Outcomes', path: '/impact', icon: 'TrendingUp' },
  ],
  ngo: [
    { label: 'NGO Overview', path: '/ngo', icon: 'LayoutDashboard' },
    { label: 'Discover Assets', path: '/assets', icon: 'Package' },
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

