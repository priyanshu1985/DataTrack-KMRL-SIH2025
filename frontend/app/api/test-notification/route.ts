import { NextRequest, NextResponse } from 'next/server';

export async function GET(request: NextRequest) {
  // Simple test endpoint to trigger frontend notification
  return NextResponse.json({
    success: true,
    message: 'Test notification endpoint called successfully',
    timestamp: new Date().toISOString()
  });
}

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();

    // Simulate some processing
    await new Promise(resolve => setTimeout(resolve, 1000));

    return NextResponse.json({
      success: true,
      message: 'Test operation completed successfully',
      data: body,
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    return NextResponse.json({
      success: false,
      error: 'Test operation failed',
      timestamp: new Date().toISOString()
    }, { status: 500 });
  }
}
