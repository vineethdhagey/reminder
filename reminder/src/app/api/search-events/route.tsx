import { NextRequest, NextResponse } from 'next/server';

export async function POST(request: NextRequest) {
  try {
    const { query } = await request.json();

    if (!query || typeof query !== 'string') {
      return NextResponse.json(
        { error: 'Query is required and must be a string' },
        { status: 400 }
      );
    }

    // Call the Flask backend API
    const flaskRes = await fetch("http://127.0.0.1:5000/api/search-events", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
    });

    if (!flaskRes.ok) {
      const errorData = await flaskRes.json().catch(() => ({ error: 'Unknown error' }));
      return NextResponse.json(
        { error: 'Failed to process query', details: errorData.error || 'Backend error' },
        { status: flaskRes.status }
      );
    }

    const data = await flaskRes.json();

    // Format response to match frontend expectations
    if (data.status === 'success') {
      return NextResponse.json({
        reply: data.reply || `Found ${data.total_found} events for "${query}".`,
        events: data.events,
        totalEvents: data.total_found,
        options: data.options || []
      });
    } else {
      return NextResponse.json(
        { error: data.error || 'Unknown error' },
        { status: 500 }
      );
    }

  } catch (error) {
    console.error('API route error:', error);
    return NextResponse.json(
      { error: 'Failed to connect to backend' },
      { status: 500 }
    );
  }
}
