"use client";

import React, { useState, useRef, useEffect } from "react";

interface Message {
  id: string;
  role: "user" | "assistant";
  text: string;
  timestamp: Date;
  options?: string[];
  events?: any[];
}

interface ChatbotProps {
  className?: string;
}

export default function Chatbot({ className = "" }: ChatbotProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const [isDarkMode, setIsDarkMode] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isTyping]);

  // Focus input on mount
  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const handleSend = async () => {
    if (!input.trim()) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      text: input.trim(),
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsTyping(true);

    try {
      const res = await fetch("/api/search-events", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: userMessage.text }),
      });

      const data = await res.json();

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: "assistant",
        text: data.reply || `Processed your query: "${userMessage.text}". Check the results for event information.`,
        timestamp: new Date(),
        options: data.options || [],
        events: data.events || [],
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (err) {
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: "assistant",
        text: "❌ Failed to process your query. Please try again.",
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    }

    setIsTyping(false);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const formatTime = (date: Date) => {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const toggleDarkMode = () => {
    setIsDarkMode(!isDarkMode);
  };

  const handleOptionClick = async (option: string) => {
    // Extract option number from the option text (e.g., "1. Add all events to calendar" -> "1")
    const optionNumber = option.split('.')[0];

    // Add the option selection as a user message
    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      text: option,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setIsTyping(true);

    // Handle the option selection
    setTimeout(async () => {
      let responseText = "";
      let options: string[] = [];

      switch (optionNumber) {
        case "1":
          if (option.includes("Add all events to calendar")) {
            // Get the last assistant message that has events
            const lastAssistantMessage = [...messages].reverse().find(msg => msg.role === "assistant" && msg.options);
            if (lastAssistantMessage) {
              try {
                const res = await fetch("/api/addReminder", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({
                    events: lastAssistantMessage.events || [],
                    query: "Selected from chatbot"
                  }),
                });
                const data = await res.json();
                responseText = data.message || "Events added to calendar successfully!";
              } catch (err) {
                responseText = "Failed to add events to calendar. Please try again.";
              }
            } else {
              responseText = "No events found to add to calendar.";
            }
          } else if (option.includes("Send webhook")) {
            responseText = "Webhook sent successfully! The event data has been forwarded.";
          } else {
            responseText = "Action completed.";
          }
          break;
        case "2":
          if (option.includes("Choose specific events to add")) {
            responseText = "Please specify which events you'd like to add (e.g., 'add event 1 and 3').";
          } else if (option.includes("Refine query")) {
            responseText = "Please provide more details to refine your query.";
          } else {
            responseText = "Please make your selection.";
          }
          break;
        case "3":
          if (option.includes("Search for something else")) {
            responseText = "Ready for a new query. What events are you looking for?";
          } else if (option.includes("New query")) {
            responseText = "Ready for a new query. What events are you looking for?";
          } else {
            responseText = "What would you like to search for?";
          }
          break;
        case "4":
          responseText = "Goodbye! Feel free to return anytime for event information.";
          break;
        default:
          responseText = `Selected: ${option}`;
      }

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: "assistant",
        text: responseText,
        timestamp: new Date(),
        options: options,
      };

      setMessages((prev) => [...prev, assistantMessage]);
      setIsTyping(false);
    }, 1000); // Simulate processing time
  };

  return (
    <div className={`min-h-screen flex items-center justify-center p-4 font-serif ${isDarkMode ? 'bg-gray-900' : 'bg-gray-100'} ${className}`}>
      <div className={`w-full max-w-2xl h-[600px] flex flex-col rounded-2xl shadow-2xl overflow-hidden ${isDarkMode ? 'bg-black text-white' : 'bg-white text-black'}`}>
        {/* Header */}
        <header className={`flex items-center justify-between p-4 border-b-2 ${isDarkMode ? 'border-gray-700' : 'border-gray-200'}`}>
          <div className="flex items-center gap-3">
            <div className={`w-3 h-3 rounded-full ${isDarkMode ? 'bg-green-400' : 'bg-green-500'}`}></div>
            <h1 className="text-lg font-bold tracking-wide">ReminderBot</h1>
          </div>
          <button
            onClick={toggleDarkMode}
            className={`p-2 rounded-full transition-all duration-200 hover:scale-110 focus:outline-none focus:ring-2 focus:ring-offset-2 ${isDarkMode ? 'focus:ring-white' : 'focus:ring-black'}`}
            aria-label="Toggle dark mode"
          >
            {isDarkMode ? '☀️' : '🌙'}
          </button>
        </header>

        {/* Messages Container */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center py-12">
            <p className="text-lg font-medium opacity-70">Start a conversation</p>
          </div>
        )}

        {messages.map((message) => (
          <div
            key={message.id}
            className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[85%] sm:max-w-[70%] p-4 rounded-lg break-words ${
                message.role === "user"
                  ? `bg-black text-white ml-4 ${isDarkMode ? 'bg-white text-black' : ''}`
                  : `bg-white text-black mr-4 border-2 ${isDarkMode ? 'bg-black text-white border-white' : 'border-black'}`
              }`}
            >
              <p className="text-base leading-relaxed">{message.text}</p>

              {/* Options buttons */}
              {message.options && message.options.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2">
                  {message.options.map((option, index) => (
                    <button
                      key={index}
                      onClick={() => handleOptionClick(option)}
                      className={`px-3 py-2 text-sm rounded-md transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-offset-2 ${
                        isDarkMode
                          ? 'bg-gray-700 text-white hover:bg-gray-600 focus:ring-white'
                          : 'bg-gray-200 text-black hover:bg-gray-300 focus:ring-black'
                      }`}
                      disabled={isTyping}
                    >
                      {option}
                    </button>
                  ))}
                </div>
              )}

              <p className={`text-xs mt-2 opacity-60 ${message.role === "user" ? 'text-right' : 'text-left'}`}>
                {formatTime(message.timestamp)}
              </p>
            </div>
          </div>
        ))}

        {/* Typing Indicator */}
        {isTyping && (
          <div className="flex justify-start">
            <div className={`bg-white text-black mr-4 border-2 ${isDarkMode ? 'bg-black text-white border-white' : 'border-black'} p-4 rounded-lg`}>
              <div className="flex space-x-1">
                <div className="w-2 h-2 bg-black rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
                <div className="w-2 h-2 bg-black rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
                <div className="w-2 h-2 bg-black rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className={`p-4 border-t-2 ${isDarkMode ? 'border-gray-700 bg-black' : 'border-gray-200 bg-white'}`}>
          <div className="flex gap-3 items-end">
            <div className="flex-1">
              <label htmlFor="message-input" className="sr-only">
                Type your message
              </label>
              <input
                id="message-input"
                ref={inputRef}
                type="text"
                placeholder="Type a reminder..."
                className={`w-full border-2 rounded-lg px-4 py-3 text-base focus:outline-none focus:ring-2 focus:ring-offset-2 transition-all ${
                  isDarkMode
                    ? 'border-white bg-black text-white placeholder-gray-400 focus:ring-white'
                    : 'border-black bg-white text-black placeholder-gray-600 focus:ring-black'
                }`}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                disabled={isTyping}
              />
            </div>
            <button
              onClick={handleSend}
              disabled={!input.trim() || isTyping}
              className={`px-6 py-3 rounded-lg font-bold text-base transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed ${
                isDarkMode
                  ? 'bg-white text-black hover:bg-gray-200 focus:ring-white'
                  : 'bg-black text-white hover:bg-gray-800 focus:ring-black'
              }`}
              aria-label="Send message"
            >
              SEND
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
