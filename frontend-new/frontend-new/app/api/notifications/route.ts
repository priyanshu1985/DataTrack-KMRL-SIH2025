import { NextRequest, NextResponse } from 'next/server';

// Mock notification data for testing
const mockNotifications = [
  {
    id: 'notif_1',
    title: 'Document Processing Complete',
    message: 'Your safety report "Monthly Safety Audit - November 2025" has been successfully processed and categorized.',
    type: 'success' as const,
    category: 'document' as const,
    priority: 'medium' as const,
    isRead: false,
    isArchived: false,
    documentId: 'doc_123',
    actionUrl: '/dashboard/document/doc_123',
    actionLabel: 'View Document',
    createdAt: new Date(Date.now() - 5 * 60 * 1000).toISOString(), // 5 minutes ago
  },
  {
    id: 'notif_2',
    title: 'Compliance Alert',
    message: 'Document "Engineering Standards Update" requires immediate attention due to regulatory changes.',
    type: 'warning' as const,
    category: 'compliance' as const,
    priority: 'high' as const,
    isRead: false,
    isArchived: false,
    actionUrl: '/dashboard/compliance',
    actionLabel: 'View Details',
    createdAt: new Date(Date.now() - 15 * 60 * 1000).toISOString(), // 15 minutes ago
  },
  {
    id: 'notif_3',
    title: 'System Maintenance',
    message: 'Scheduled maintenance will occur tonight from 2:00 AM to 4:00 AM. Document processing may be temporarily unavailable.',
    type: 'info' as const,
    category: 'system' as const,
    priority: 'low' as const,
    isRead: true,
    isArchived: false,
    createdAt: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(), // 2 hours ago
  },
  {
    id: 'notif_4',
    title: 'Document Upload Failed',
    message: 'Upload of "Financial Report Q4" failed due to file corruption. Please try uploading again.',
    type: 'error' as const,
    category: 'document' as const,
    priority: 'medium' as const,
    isRead: false,
    isArchived: false,
    actionUrl: '/dashboard/upload',
    actionLabel: 'Try Again',
    createdAt: new Date(Date.now() - 30 * 60 * 1000).toISOString(), // 30 minutes ago
  },
  {
    id: 'notif_5',
    title: 'New User Registered',
    message: 'Sarah Johnson (Operations Manager) has joined the system and requires access approval.',
    type: 'info' as const,
    category: 'user' as const,
    priority: 'medium' as const,
    isRead: false,
    isArchived: false,
    actionUrl: '/dashboard/users',
    actionLabel: 'Manage Users',
    createdAt: new Date(Date.now() - 45 * 60 * 1000).toISOString(), // 45 minutes ago
  }
];

export async function GET(request: NextRequest) {
  try {
    // In a real app, you would fetch from database based on user ID
    const { searchParams } = new URL(request.url);
    const userId = searchParams.get('userId');
    const limit = parseInt(searchParams.get('limit') || '50');
    const offset = parseInt(searchParams.get('offset') || '0');
    const category = searchParams.get('category');
    const isRead = searchParams.get('isRead');

    let filteredNotifications = [...mockNotifications];

    // Apply filters
    if (category) {
      filteredNotifications = filteredNotifications.filter(n => n.category === category);
    }

    if (isRead !== null) {
      const readFilter = isRead === 'true';
      filteredNotifications = filteredNotifications.filter(n => n.isRead === readFilter);
    }

    // Apply pagination
    const paginatedNotifications = filteredNotifications
      .sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime())
      .slice(offset, offset + limit);

    const unreadCount = mockNotifications.filter(n => !n.isRead && !n.isArchived).length;

    return NextResponse.json({
      success: true,
      data: {
        notifications: paginatedNotifications,
        unreadCount,
        total: filteredNotifications.length,
        hasMore: offset + limit < filteredNotifications.length,
      }
    });
  } catch (error) {
    console.error('Failed to fetch notifications:', error);
    return NextResponse.json(
      { success: false, error: 'Failed to fetch notifications' },
      { status: 500 }
    );
  }
}

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { title, message, type, category, priority, userId, documentId, actionUrl } = body;

    // Validate required fields
    if (!title || !message || !type || !category) {
      return NextResponse.json(
        { success: false, error: 'Missing required fields' },
        { status: 400 }
      );
    }

    // In a real app, you would save to database
    const notification = {
      id: `notif_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      title,
      message,
      type,
      category,
      priority: priority || 'medium',
      isRead: false,
      isArchived: false,
      userId,
      documentId,
      actionUrl,
      actionLabel: actionUrl ? 'View Details' : undefined,
      createdAt: new Date().toISOString(),
    };

    // Here you would also trigger real-time updates via WebSocket/SSE

    return NextResponse.json({
      success: true,
      data: notification,
      message: 'Notification created successfully'
    });
  } catch (error) {
    console.error('Failed to create notification:', error);
    return NextResponse.json(
      { success: false, error: 'Failed to create notification' },
      { status: 500 }
    );
  }
}

export async function PATCH(request: NextRequest) {
  try {
    const { searchParams } = new URL(request.url);
    const notificationId = searchParams.get('id');
    const body = await request.json();

    if (!notificationId) {
      return NextResponse.json(
        { success: false, error: 'Notification ID required' },
        { status: 400 }
      );
    }

    // In a real app, you would update in database
    console.log(`Updating notification ${notificationId}:`, body);

    return NextResponse.json({
      success: true,
      message: 'Notification updated successfully'
    });
  } catch (error) {
    console.error('Failed to update notification:', error);
    return NextResponse.json(
      { success: false, error: 'Failed to update notification' },
      { status: 500 }
    );
  }
}

export async function DELETE(request: NextRequest) {
  try {
    const { searchParams } = new URL(request.url);
    const notificationId = searchParams.get('id');

    if (!notificationId) {
      return NextResponse.json(
        { success: false, error: 'Notification ID required' },
        { status: 400 }
      );
    }

    // In a real app, you would delete from database
    console.log(`Deleting notification ${notificationId}`);

    return NextResponse.json({
      success: true,
      message: 'Notification deleted successfully'
    });
  } catch (error) {
    console.error('Failed to delete notification:', error);
    return NextResponse.json(
      { success: false, error: 'Failed to delete notification' },
      { status: 500 }
    );
  }
}
