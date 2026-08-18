"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import { useAuth } from "@/contexts/auth-context";
import { useLanguage } from "@/contexts/language-context";
import { getAllowedRoutes } from "@/lib/rbac";
import { 
  LayoutDashboard, 
  Upload, 
  Search, 
  FileText, 
  Shield, 
  Settings,
  Users,
  BarChart3,
  MessageSquare,
  ChevronRight,
  X
} from "lucide-react";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";

interface SidebarProps {
  isCollapsed?: boolean;
  onToggle?: () => void;
  isMobileOpen?: boolean;
  onMobileClose?: () => void;
}

// ✅ All navigation items (RBAC will filter based on role)
const allNavigationItems = [
  { titleKey: "nav.dashboard", href: "/dashboard", icon: LayoutDashboard, color: "text-blue-500", bgColor: "bg-blue-500/10" },
  { titleKey: "sidebar.uploadDocuments", href: "/upload", icon: Upload, color: "text-green-500", bgColor: "bg-green-500/10" },
  { titleKey: "sidebar.searchBrowse", href: "/search", icon: Search, color: "text-purple-500", bgColor: "bg-purple-500/10" },
  { titleKey: "sidebar.aiAssistant", href: "/rag", icon: MessageSquare, color: "text-orange-500", bgColor: "bg-orange-500/10" },
  { titleKey: "nav.compliance", href: "/compliance", icon: Shield, color: "text-amber-500", bgColor: "bg-amber-500/10" },
  { titleKey: "nav.analytics", href: "/analytics", icon: BarChart3, color: "text-cyan-500", bgColor: "bg-cyan-500/10" },
  { titleKey: "sidebar.userManagement", href: "/users", icon: Users, color: "text-pink-500", bgColor: "bg-pink-500/10" },
  { titleKey: "nav.settings", href: "/settings", icon: Settings, color: "text-gray-500", bgColor: "bg-gray-500/10" },
];

export const Sidebar = ({ 
  isCollapsed = false, 
  onToggle, 
  isMobileOpen = false, 
  onMobileClose 
}: SidebarProps) => {
  const pathname = usePathname();
  const { role, loading } = useAuth();
  const { t } = useLanguage();

  // ✅ Show loading state
  if (loading) {
    return (
      <aside className="hidden lg:block w-64 border-r border-border dark:border-neutral-800 bg-card dark:bg-neutral-900/50 backdrop-blur-sm h-[calc(100vh-5rem)] sticky top-20">
        <div className="p-4">
          <div className="text-sm text-muted-foreground">Loading...</div>
        </div>
      </aside>
    );
  }

  // ✅ Filter navigation based on user role
  const allowedRoutes = getAllowedRoutes(role || 'viewer');

  // ✅ FIX: Exact path matching
  const navigationItems = allNavigationItems.filter(item =>
    allowedRoutes.some(route => route.path === item.href)
  );

  // Navigation content component (reused in both desktop and mobile)
  const NavigationContent = ({ onItemClick }: { onItemClick?: () => void }) => (
    <nav className="space-y-1">
      {navigationItems.map((item) => {
        const isActive = pathname === item.href;
        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={onItemClick}
            className={cn(
              "flex items-center gap-3 px-3 py-3 lg:py-2.5 rounded-xl text-sm transition-all duration-200 group",
              isActive
                ? "bg-primary text-primary-foreground font-medium shadow-md shadow-primary/25"
                : "text-muted-foreground hover:text-foreground hover:bg-muted/80"
            )}
          >
            <div className={cn(
              "p-1.5 rounded-lg transition-colors",
              isActive ? "bg-primary-foreground/20" : item.bgColor
            )}>
              <item.icon className={cn(
                "h-4 w-4",
                isActive ? "text-primary-foreground" : item.color
              )} />
            </div>
            <span className="flex-1">{t(item.titleKey as any) || item.titleKey}</span>
            <ChevronRight className={cn(
              "h-4 w-4 opacity-0 -translate-x-2 transition-all",
              isActive ? "opacity-100 translate-x-0" : "group-hover:opacity-50 group-hover:translate-x-0"
            )} />
          </Link>
        );
      })}
    </nav>
  );

  // Help section component
  const HelpSection = () => (
    <div className="rounded-xl bg-gradient-to-br from-primary/10 via-primary/5 to-transparent border border-primary/20 p-4">
      <div className="flex items-center gap-3 mb-2">
        <div className="p-2 rounded-lg bg-primary/10">
          <FileText className="h-4 w-4 text-primary" />
        </div>
        <span className="text-sm font-medium">{t('sidebar.needHelp') || 'Need Help?'}</span>
      </div>
      <p className="text-xs text-muted-foreground mb-3">
        {t('sidebar.helpDescription') || 'Check our documentation for guides and tutorials.'}
      </p>
      <Link 
        href="/docs" 
        className="text-xs text-primary font-medium hover:underline"
      >
        {t('sidebar.viewDocumentation') || 'View Documentation'} →
      </Link>
    </div>
  );

  return (
    <>
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 border-r border-border dark:border-neutral-800 bg-card dark:bg-neutral-900/50 backdrop-blur-sm h-[calc(100vh-5rem)] sticky top-20">
        <div className="p-4">
          <NavigationContent />
        </div>
        
        {/* Bottom section - Desktop */}
        <div className="absolute bottom-4 left-4 right-4">
          <HelpSection />
        </div>

        {/* ✅ Debug info (remove in production) */}
        {process.env.NODE_ENV === 'development' && (
          <div className="px-4 py-2 text-xs text-muted-foreground border-t">
            Role: {role || 'none'} | Items: {navigationItems.length}
          </div>
        )}
      </aside>

      {/* Mobile Sidebar Drawer */}
      <Sheet open={isMobileOpen} onOpenChange={(open) => !open && onMobileClose?.()}>
        <SheetContent side="left" className="w-[280px] sm:w-[320px] p-0">
          <SheetHeader className="px-4 py-4 border-b border-border">
            <div className="flex items-center justify-between">
              <div className="flex items-baseline gap-2">
                <SheetTitle className="text-lg font-semibold">DataTrack</SheetTitle>
                <span className="text-xs text-muted-foreground">for KMRL</span>
              </div>
            </div>
          </SheetHeader>
          
          <div className="px-4 py-4 overflow-y-auto h-[calc(100vh-8rem)]">
            <NavigationContent onItemClick={onMobileClose} />
          </div>

          {/* Bottom section - Mobile */}
          <div className="absolute bottom-4 left-4 right-4">
            <HelpSection />
          </div>
        </SheetContent>
      </Sheet>
    </>
  );
};
