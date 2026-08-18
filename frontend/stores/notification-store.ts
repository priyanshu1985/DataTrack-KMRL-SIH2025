import { create } from 'zustand';
import { devtools } from 'zustand/middleware';

export interface InAppNotification {
  id: string;
  title: string;
  message: string;
  type: 'info' | 'success' | 'warning' | 'error' | 'document';
  category: 'system' | 'document' | 'compliance' | 'security' | 'user';
  priority: 'low' | 'medium' | 'high' | 'critical';
  isRead: boolean;
  isArchived: boolean;
  userId?: string;
  documentId?: string;
  actionUrl?: string;
  actionLabel?: string;
  createdAt: string;
  readAt?: string;
  metadata?: Record<string, any>;
}

interface NotificationFilters {
  category?: string;
  type?: string;
  priority?: string;
  isRead?: boolean;
  isArchived?: boolean;
}

interface NotificationStore {
  notifications: InAppNotification[];
  unreadCount: number;
  loading: boolean;
  filters: NotificationFilters;

  // Actions
  setNotifications: (notifications: InAppNotification[]) => void;
  fetchNotifications: (userId: string) => Promise<void>;
  addNotification: (notification: Omit<InAppNotification, 'id' | 'createdAt'>) => void;
  markAsRead: (notificationId: string) => void;
  markAllAsRead: () => void;
  archiveNotification: (notificationId: string) => void;
  deleteNotification: (notificationId: string) => void;
  clearAll: () => void;
  setFilters: (filters: NotificationFilters) => void;
  clearFilters: () => void;
  setLoading: (loading: boolean) => void;

  // Computed
  getFilteredNotifications: () => InAppNotification[];
  getUnreadCount: () => number;
  getNotificationsByCategory: (category: string) => InAppNotification[];
  getRecentNotifications: (limit?: number) => InAppNotification[];
}

export const useNotificationStore = create<NotificationStore>()(
  devtools(
    (set, get) => ({
      notifications: [],
      unreadCount: 0,
      loading: false,
      filters: {},

      setNotifications: (notifications) =>
        set({
          notifications,
          unreadCount: notifications.filter(n => !n.isRead).length
        }),

      // Fetch notifications from backend
      fetchNotifications: async (userId: string) => {
        set({ loading: true });
        try {
          const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001';
          const response = await fetch(`${apiUrl}/api/notifications?user_id=${userId}`);
          const result = await response.json();

          if (result.success && result.notifications) {
            const formattedNotifications = result.notifications.map((n: any) => ({
              id: n.id,
              title: n.title,
              message: n.message,
              type: n.type || 'info',
              category: 'document',
              priority: n.priority || 'medium',
              isRead: false,
              isArchived: false,
              documentId: n.document_id,
              createdAt: n.created_at,
              userId: n.user_id
            }));

            set({
              notifications: formattedNotifications,
              unreadCount: formattedNotifications.length,
              loading: false
            });
          } else {
            set({ loading: false });
          }
        } catch (error) {
          console.error('Failed to fetch notifications:', error);
          set({ loading: false });
        }
      },

      addNotification: (notificationData) => {
        const notification: InAppNotification = {
          ...notificationData,
          id: `notif_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
          createdAt: new Date().toISOString(),
        };

        set((state) => ({
          notifications: [notification, ...state.notifications],
          unreadCount: state.unreadCount + 1,
        }));
      },

      markAsRead: (notificationId) =>
        set((state) => ({
          notifications: state.notifications.map((n) =>
            n.id === notificationId
              ? { ...n, isRead: true, readAt: new Date().toISOString() }
              : n
          ),
          unreadCount: Math.max(0, state.unreadCount - 1),
        })),

      markAllAsRead: () =>
        set((state) => ({
          notifications: state.notifications.map((n) => ({
            ...n,
            isRead: true,
            readAt: n.readAt || new Date().toISOString(),
          })),
          unreadCount: 0,
        })),

      archiveNotification: (notificationId) =>
        set((state) => ({
          notifications: state.notifications.map((n) =>
            n.id === notificationId ? { ...n, isArchived: true } : n
          ),
        })),

      deleteNotification: (notificationId) =>
        set((state) => ({
          notifications: state.notifications.filter((n) => n.id !== notificationId),
          unreadCount: state.notifications.find(n => n.id === notificationId && !n.isRead)
            ? state.unreadCount - 1
            : state.unreadCount,
        })),

      clearAll: () => set({ notifications: [], unreadCount: 0 }),

      setFilters: (filters) => set({ filters }),

      clearFilters: () => set({ filters: {} }),

      setLoading: (loading) => set({ loading }),

      // Computed functions
      getFilteredNotifications: () => {
        const { notifications, filters } = get();
        return notifications.filter((notification) => {
          if (filters.category && notification.category !== filters.category) return false;
          if (filters.type && notification.type !== filters.type) return false;
          if (filters.priority && notification.priority !== filters.priority) return false;
          if (filters.isRead !== undefined && notification.isRead !== filters.isRead) return false;
          if (filters.isArchived !== undefined && notification.isArchived !== filters.isArchived) return false;
          return true;
        });
      },

      getUnreadCount: () => {
        const { notifications } = get();
        return notifications.filter(n => !n.isRead && !n.isArchived).length;
      },

      getNotificationsByCategory: (category) => {
        const { notifications } = get();
        return notifications.filter(n => n.category === category && !n.isArchived);
      },

      getRecentNotifications: (limit = 10) => {
        const { notifications } = get();
        return notifications
          .filter(n => !n.isArchived)
          .sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime())
          .slice(0, limit);
      },
    }),
    {
      name: 'notification-store',
    }
  )
);
