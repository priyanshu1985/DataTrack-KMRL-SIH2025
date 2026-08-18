"use client";

import { useToast } from "@/hooks/use-toast";
import { createComplianceNotification, createDocumentNotification, createSystemNotification, useNotificationStore } from "@/stores/notification-store";
import { useEffect } from "react";

export function NotificationProvider({ children }: { children: React.ReactNode }) {
  const { toast } = useToast();
  const { setNotifications, addNotification, setLoading } = useNotificationStore();

  // Initialize notifications
  useEffect(() => {
    const loadNotifications = async () => {
      setLoading(true);
      try {
        const response = await fetch('/api/notifications');
        const result = await response.json();

        if (result.success) {
          setNotifications(result.data.notifications || []);
        }
      } catch (error) {
        console.error('Failed to load notifications:', error);
        toast({
          title: "Failed to load notifications",
          description: "Unable to fetch your notifications. Please try again.",
          variant: "destructive",
        });
      } finally {
        setLoading(false);
      }
    };

    loadNotifications();
  }, [setNotifications, setLoading, toast]);

  // Simulate real-time notifications for demo
  useEffect(() => {
    const simulateNotifications = () => {
      const notifications = [
        createDocumentNotification(
          "Document Analysis Complete",
          "AI analysis finished for 'Safety Protocol v2.1'. The document has been categorized and indexed.",
          "doc_new_" + Date.now(),
          "success"
        ),
        createSystemNotification(
          "Backup Complete",
          "Daily system backup completed successfully. All data is secure.",
          "success",
          "low"
        ),
        createComplianceNotification(
          "Compliance Review Required",
          "Monthly compliance review is due in 3 days. Please review pending documents.",
          "high",
          "/dashboard/compliance"
        ),
        // Processing error removed - will show real errors from API
      ];

      // Add notifications at random intervals for demo
      notifications.forEach((notification, index) => {
        setTimeout(() => {
          addNotification(notification);

          // Show toast for high priority notifications
          if (notification.priority === 'high' || notification.priority === 'critical') {
            toast({
              title: notification.title,
              description: notification.message,
              variant: notification.type === 'error' ? 'destructive' : 'default',
            });
          }
        }, (index + 1) * 10000); // 10s, 20s, 30s, 40s intervals
      });
    };

    // Start simulation after 5 seconds
    const timer = setTimeout(simulateNotifications, 5000);
    return () => clearTimeout(timer);
  }, [addNotification, toast]);

  return <>{children}</>;
}
