import { NextResponse } from "next/server";

export async function POST(req: Request) {
  try {
    const { events, query } = await req.json();

    // Call your Flask backend
    const flaskRes = await fetch("http://127.0.0.1:5000/api/add-reminders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ events: events || [], query: query || "Selected from chatbot" }),
    });

    const data = await flaskRes.json();

    return NextResponse.json(data);
  } catch (error) {
    console.error("Error talking to Flask:", error);
    return NextResponse.json(
      { error: "Failed to connect to backend" },
      { status: 500 }
    );
  }
}
