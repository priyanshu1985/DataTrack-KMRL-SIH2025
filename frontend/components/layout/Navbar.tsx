"use client";

import { NotificationCenter } from "@/components/notification-center";
import { ThemeToggle } from "@/components/theme-toggle";
import { LanguageToggle } from "@/components/language-toggle";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger
} from "@/components/ui/dropdown-menu";
import { useAuth } from "@/contexts/auth-context";
import { useLanguage } from "@/contexts/language-context";
import { getRoleDisplayName, getRoleBadgeColor } from "@/lib/rbac";
import { LogOut, Settings, User, ChevronDown, Menu } from "lucide-react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import Image from "next/image";

interface NavbarProps {
  onMobileMenuToggle?: () => void;
}

export const Navbar = ({ onMobileMenuToggle }: NavbarProps) => {
  const router = useRouter();
  const { user, role, signOut } = useAuth();
  const { t } = useLanguage();

  const handleLogout = async () => {
    try {
      await signOut();
      toast.success("Logged out successfully");
      router.push('/login');
    } catch (error) {
      console.error('Failed to sign out:', error);
      toast.error("Failed to log out");
    }
  };

  return (
    <header className="h-16 lg:h-20 border-b border-border dark:border-neutral-800 bg-background dark:bg-neutral-950/95 backdrop-blur-md px-3 sm:px-4 lg:px-6 flex items-center justify-between sticky top-0 z-50 shadow-sm dark:shadow-neutral-900/50">
      <div className="flex items-center gap-2 sm:gap-3 lg:gap-4">
        {/* Hamburger Menu - Mobile Only */}
        {onMobileMenuToggle && (
          <Button 
            variant="ghost" 
            size="icon"
            className="lg:hidden h-9 w-9"
            onClick={onMobileMenuToggle}
            aria-label="Toggle menu"
          >
            <Menu className="h-5 w-5" />
          </Button>
        )}

        {/* Logo + Text */}
        <div className="flex items-center gap-2 sm:gap-3">
          <Image 
            src="/images/Dark-logo.svg" 
            alt="DataTrack Logo" 
            width={32} 
            height={32} 
            className="h-10 w-10 sm:h-12 sm:w-12 lg:h-16 lg:w-16"
            priority
          />
          <div className="flex flex-col">
            <span className="font-bold text-base sm:text-lg lg:text-xl tracking-tight bg-gradient-to-r from-gray-900 via-gray-700 to-gray-500 dark:from-gray-100 dark:via-gray-300 dark:to-gray-500 bg-clip-text text-transparent">{t('brand.name') || 'DataTrack'}</span>
            <span className="hidden sm:block text-[9px] lg:text-[10px] text-muted-foreground uppercase tracking-widest">{t('brand.tagline') || 'for KMRL'}</span>
          </div>
        </div>

        {/* ✅ Show role badge */}
        {role && (
          <Badge variant={getRoleBadgeColor(role) as any} className="text-xs hidden md:inline-flex">
            {getRoleDisplayName(role)}
          </Badge>
        )}
      </div>

      <div className="flex items-center gap-0.1 sm:gap-0.5 lg:gap-2">
        {/* Language Toggle */}
        <LanguageToggle />

        {/* Theme Toggle */}
        <ThemeToggle />

        {/* Notifications */}
        <NotificationCenter />

        {/* User Menu */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="flex items-center gap-2 lg:gap-3 px-2 lg:px-3 py-2 h-auto hover:bg-muted/80 rounded-xl">
              <div className="w-8 h-8 lg:w-9 lg:h-9 rounded-full bg-gradient-to-br from-primary to-primary/60 text-primary-foreground flex items-center justify-center text-xs lg:text-sm font-semibold shadow-md shadow-primary/25">
                {(user as any)?.name?.substring(0, 2).toUpperCase() || user?.email?.substring(0, 2).toUpperCase() || 'U'}
              </div>
              <div className="hidden lg:flex flex-col items-start">
                <span className="text-sm font-medium">{(user as any)?.name || user?.email || 'User'}</span>
                <span className="text-xs text-muted-foreground">{user?.email}</span>
              </div>
              <ChevronDown className="h-4 w-4 text-muted-foreground hidden lg:block" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-64 p-2">
            <DropdownMenuLabel className="font-normal">
              <div className="flex flex-col space-y-1">
                <p className="text-sm font-medium">{(user as any)?.name || user?.email || 'User'}</p>
                <p className="text-xs text-muted-foreground truncate">{user?.email}</p>
                {role && (
                  <p className="text-xs text-muted-foreground">
                    {getRoleDisplayName(role)}
                  </p>
                )}
              </div>
            </DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={() => router.push("/profile")} className="cursor-pointer rounded-lg">
              <User className="h-4 w-4 mr-3 text-muted-foreground" />
              {t('user.profile') || 'Profile'}
            </DropdownMenuItem>
            <DropdownMenuItem onClick={() => router.push("/settings")} className="cursor-pointer rounded-lg">
              <Settings className="h-4 w-4 mr-3 text-muted-foreground" />
              {t('user.settings') || 'Settings'}
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={handleLogout} className="cursor-pointer rounded-lg text-red-600 focus:text-red-600 focus:bg-red-50 dark:focus:bg-red-950/50">
              <LogOut className="h-4 w-4 mr-3" />
              {t('user.logout') || 'Sign out'}
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  );
};
