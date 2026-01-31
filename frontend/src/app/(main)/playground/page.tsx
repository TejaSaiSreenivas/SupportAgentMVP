'use client';

import { useAuth } from '@/hooks/useAuth';
import { apiClient } from '@/lib/api';
import { useEffect, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

export const dynamic = 'force-dynamic';

interface Message {
  role: 'user' | 'assistant';
  content: string;
}

export default function Playground() {
  const { currentProject } = useAuth();
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [loadingStartTime, setLoadingStartTime] = useState<number | null>(null);
  const [elapsedTime, setElapsedTime] = useState(0);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Timer effect for showing elapsed time during loading
  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (isLoading && loadingStartTime) {
      interval = setInterval(() => {
        setElapsedTime(Math.floor((Date.now() - loadingStartTime) / 1000));
      }, 1000);
    }
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [isLoading, loadingStartTime]);

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    if (!currentProject) {
      setError('Please select a project first');
      return;
    }

    const userMessage: Message = { role: 'user', content: input };
    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);
    setError('');
    setLoadingStartTime(Date.now());
    setElapsedTime(0);

    try {
      console.log('🚀 Sending message to playground...');
      const response = await apiClient.playground(input, currentProject.id);
      console.log('✅ Received response from playground');
      const assistantMessage: Message = {
        role: 'assistant',
        content: response.response,
      };
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (err) {
      console.error('❌ Playground error:', err);
      setError(err instanceof Error ? err.message : 'Failed to get response');
    } finally {
      setIsLoading(false);
      setLoadingStartTime(null);
      setElapsedTime(0);
    }
  };

  // Show project selection prompt if no project is selected
  if (!currentProject) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50 p-8">
        <div className="max-w-2xl mx-auto mt-20">
          <div className="bg-white/80 backdrop-blur-sm border border-yellow-200 rounded-2xl p-8 shadow-lg hover:shadow-xl transition-shadow duration-300">
            <div className="text-center">
              <div className="text-6xl mb-4">📂</div>
              <h2 className="text-2xl font-bold text-gray-900 mb-3">No Project Selected</h2>
              <p className="text-gray-600 mb-2">
                Please select a project from the sidebar to start chatting.
              </p>
              <p className="text-sm text-gray-500">
                The AI assistant will answer questions based on documents in the selected project.
              </p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50 p-8">
      <div className="max-w-6xl mx-auto h-[calc(100vh-160px)] flex flex-col bg-white/80 backdrop-blur-sm rounded-2xl shadow-2xl">
        {/* Chat Header */}
        <div className="bg-gradient-to-r from-blue-600 to-purple-600 px-8 py-5 rounded-t-2xl">
          <h2 className="text-2xl font-bold text-white flex items-center gap-2">
            <span>💬</span>
            <span>Chat Playground</span>
          </h2>
          <p className="text-sm text-blue-100 mt-1">Project: {currentProject.name}</p>
        </div>

        {/* Chat Messages */}
        <div className="flex-1 overflow-y-auto p-8 bg-gradient-to-b from-gray-50/50 to-transparent">
          {messages.length === 0 ? (
            <div className="flex items-center justify-center h-full">
              <div className="text-center max-w-md">
                <div className="text-7xl mb-6 animate-bounce">💬</div>
                <h3 className="text-2xl font-bold text-gray-800 mb-3">Start a conversation!</h3>
                <p className="text-gray-600 mb-6">Ask me anything about the documents in this project.</p>
                <div className="bg-gradient-to-r from-blue-100 to-purple-100 rounded-xl p-4">
                  <p className="text-sm text-gray-700">💡 Try asking about specific topics, concepts, or request summaries</p>
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-6">
              {messages.map((msg, idx) => (
                <div
                  key={idx}
                  className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'} animate-fade-in`}
                >
                  <div
                    className={`max-w-3xl px-6 py-4 rounded-2xl shadow-md hover:shadow-lg transition-all duration-300 ${
                      msg.role === 'user'
                        ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white'
                        : 'bg-white text-gray-900 border border-gray-200'
                    }`}
                  >
                    {msg.role === 'assistant' ? (
                      <div className="prose prose-sm max-w-none prose-pre:bg-gray-800 prose-pre:text-gray-100 prose-code:text-blue-600 prose-code:bg-gray-200 prose-code:px-1 prose-code:py-0.5 prose-code:rounded">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                          {msg.content}
                        </ReactMarkdown>
                      </div>
                    ) : (
                      <div className="whitespace-pre-wrap">{msg.content}</div>
                    )}
                  </div>
                </div>
              ))}
              {isLoading && (
                <div className="flex flex-col justify-start gap-3 animate-fade-in">
                  <div className="bg-white border border-gray-200 text-gray-900 px-6 py-4 rounded-2xl shadow-md">
                    <div className="flex items-center gap-3">
                      <div className="flex gap-1.5">
                        <div className="w-3 h-3 bg-gradient-to-r from-blue-500 to-purple-500 rounded-full animate-bounce"></div>
                        <div className="w-3 h-3 bg-gradient-to-r from-purple-500 to-pink-500 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                        <div className="w-3 h-3 bg-gradient-to-r from-pink-500 to-blue-500 rounded-full animate-bounce" style={{ animationDelay: '0.4s' }}></div>
                      </div>
                      <span className="text-sm text-gray-600 font-medium">AI is thinking...</span>
                    </div>
                  </div>
                  {elapsedTime > 0 && (
                    <div className="text-xs text-gray-500 ml-3 flex items-center gap-2">
                      <div className="w-2 h-2 bg-blue-500 rounded-full animate-pulse"></div>
                      <span>Processing... <span className="font-semibold">{elapsedTime}s</span></span>
                      {elapsedTime > 30 && <span className="text-blue-600">(This may take up to 2 minutes)</span>}
                    </div>
                  )}
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Error Message */}
        {error && (
          <div className="mx-8 mb-4 px-6 py-4 bg-red-50 border border-red-200 rounded-xl text-red-700 text-sm shadow-sm animate-fade-in">
            <div className="flex items-center gap-2">
              <span className="text-lg">⚠️</span>
              <span>{error}</span>
            </div>
          </div>
        )}

        {/* Input Area */}
        <div className="border-t border-gray-200 bg-white p-6 rounded-b-2xl">
          <form onSubmit={handleSendMessage} className="flex gap-3">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a question..."
              disabled={isLoading}
              className="flex-1 px-6 py-4 border-2 border-gray-200 rounded-2xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none disabled:opacity-50 transition-all duration-200 text-gray-900 placeholder-gray-400"
            />
            <button
              type="submit"
              disabled={isLoading || !input.trim()}
              className="bg-gradient-to-r from-blue-600 to-purple-600 text-white px-8 py-4 rounded-2xl font-semibold hover:from-blue-700 hover:to-purple-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-lg hover:shadow-xl flex items-center gap-2"
            >
              <span>Send</span>
              <span className="text-lg">→</span>
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
