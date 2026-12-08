"use client";

import { AuthGuard } from "@/components/auth/auth-guard";
import { Navbar } from "@/components/layout/Navbar";
import { Sidebar } from "@/components/layout/Sidebar";
import { NotificationProvider } from "@/components/notification-provider";
import { RealtimeProvider } from "@/contexts/realtime-context";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 30 * 1000,
            gcTime: 5 * 60 * 1000,
            refetchOnWindowFocus: false,
            retry: 1,
          },
        },
      })
  );
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false);

  return (
    <AuthGuard>
      <QueryClientProvider client={queryClient}>
        <NotificationProvider>
          <RealtimeProvider>
            <div className="min-h-screen bg-gradient-to-br from-background via-background to-muted/20 dark:from-black dark:via-neutral-950 dark:to-black">
              <Navbar onMobileMenuToggle={() => setIsMobileSidebarOpen(true)} />
              <div className="flex">
                <Sidebar 
                  isCollapsed={isSidebarCollapsed}
                  onToggle={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
                  isMobileOpen={isMobileSidebarOpen}
                  onMobileClose={() => setIsMobileSidebarOpen(false)}
                />
                <main className="flex-1 p-4 sm:p-6 lg:p-8 overflow-auto bg-background/30 dark:bg-black/20">
                  <div className="max-w-7xl mx-auto">
                    {children}
                  </div>
                </main>
              </div>
            </div>
          </RealtimeProvider>
        </NotificationProvider>
      </QueryClientProvider>
    </AuthGuard>
  );
}
