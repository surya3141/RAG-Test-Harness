import type { Metadata } from 'next';
import Link from 'next/link';
import './globals.css';
import {
  BeakerIcon,
  ClipboardDocumentListIcon,
  ChartBarIcon,
  ShieldCheckIcon,
  BellAlertIcon,
  ArrowTrendingUpIcon,
  Cog6ToothIcon,
  HomeIcon,
} from './icons';

export const metadata: Metadata = {
  title: 'RAG Test Harness',
  description: 'Comprehensive RAG evaluation framework for AI quality assurance',
};

interface NavItemProps {
  href: string;
  icon: React.ReactNode;
  label: string;
}

function NavItem({ href, icon, label }: NavItemProps) {
  return (
    <Link
      href={href}
      className="flex items-center gap-3 px-3 py-2 text-sm rounded-lg text-dark-300 hover:text-white hover:bg-dark-700/50 transition-colors"
    >
      {icon}
      {label}
    </Link>
  );
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="flex min-h-screen bg-dark-950">
        {/* Sidebar */}
        <aside className="fixed inset-y-0 left-0 w-64 bg-dark-900/80 backdrop-blur-xl border-r border-dark-700/50 flex flex-col z-50">
          {/* Logo */}
          <div className="p-6 border-b border-dark-700/50">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-primary-500 to-primary-700 flex items-center justify-center">
                <BeakerIcon className="w-5 h-5 text-white" />
              </div>
              <div>
                <h1 className="font-bold text-white text-base">RAG Test Harness</h1>
                <p className="text-xs text-dark-400">Quality Evaluation</p>
              </div>
            </div>
          </div>

          {/* Navigation */}
          <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
            <p className="px-3 mb-2 text-xs font-semibold text-dark-500 uppercase tracking-wider">
              Overview
            </p>
            <NavItem href="/" icon={<HomeIcon className="w-4 h-4" />} label="Dashboard" />

            <p className="px-3 mt-5 mb-2 text-xs font-semibold text-dark-500 uppercase tracking-wider">
              Testing
            </p>
            <NavItem href="/test-sets" icon={<ClipboardDocumentListIcon className="w-4 h-4" />} label="Test Sets" />
            <NavItem href="/evaluations" icon={<BeakerIcon className="w-4 h-4" />} label="Evaluations" />
            <NavItem href="/results" icon={<ChartBarIcon className="w-4 h-4" />} label="Results & Diffs" />

            <p className="px-3 mt-5 mb-2 text-xs font-semibold text-dark-500 uppercase tracking-wider">
              Quality
            </p>
            <NavItem href="/quality-gates" icon={<ShieldCheckIcon className="w-4 h-4" />} label="Quality Gates" />
            <NavItem href="/trends" icon={<ArrowTrendingUpIcon className="w-4 h-4" />} label="Trends" />
            <NavItem href="/alerts" icon={<BellAlertIcon className="w-4 h-4" />} label="Alerts" />
          </nav>

          {/* Footer */}
          <div className="p-4 border-t border-dark-700/50">
            <div className="flex items-center gap-3 px-3 py-2">
              <div className="w-7 h-7 rounded-full bg-primary-600 flex items-center justify-center">
                <Cog6ToothIcon className="w-4 h-4 text-white" />
              </div>
              <div>
                <p className="text-xs font-medium text-dark-300">v1.0.0</p>
                <p className="text-xs text-dark-500">Settings</p>
              </div>
            </div>
          </div>
        </aside>

        {/* Main Content */}
        <main className="flex-1 ml-64 p-8">{children}</main>
      </body>
    </html>
  );
}
