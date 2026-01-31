'use client';

import { useAuth } from '@/hooks/useAuth';
import { apiClient } from '@/lib/api';
import { useEffect, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faPaperPlane, faRobot } from '@fortawesome/free-solid-svg-icons';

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
  const [chatStartTime] = useState<number>(Date.now());
  const [chatElapsedTime, setChatElapsedTime] = useState(0);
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

  // Timer effect for chat session elapsed time
  useEffect(() => {
    const interval = setInterval(() => {
      setChatElapsedTime(Math.floor((Date.now() - chatStartTime) / 1000));
    }, 1000);
    return () => clearInterval(interval);
  }, [chatStartTime]);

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
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-7xl mx-auto h-[calc(100vh-100px)] flex flex-col bg-white rounded-lg shadow-md border border-gray-200">
        {/* Chat Header */}
        <div className="bg-slate-700 px-6 py-3 rounded-t-lg border-b border-gray-300">
          <div className="flex justify-between items-center">
            <div>
              <h2 className="text-lg font-semibold text-white flex items-center gap-2">
                <FontAwesomeIcon icon={faRobot} className="text-slate-300 w-4 h-4" />
                <span>Chat Playground</span>
              </h2>
              <p className="text-xs text-slate-300 mt-0.5">Project: {currentProject.name}</p>
            </div>
            <div className="text-right">
              <p className="text-xs text-slate-300">Session Time</p>
              <p className="text-sm font-semibold text-white">
                {Math.floor(chatElapsedTime / 60)}:{(chatElapsedTime % 60).toString().padStart(2, '0')}
              </p>
            </div>
          </div>
        </div>

        {/* Chat Messages */}
        <div className="flex-1 overflow-y-auto p-6 bg-gray-50">
          {messages.length === 0 ? (
            <div className="flex items-center justify-center h-full">
              <div className="text-center max-w-md">
                <FontAwesomeIcon icon={faRobot} className="text-gray-400 w-16 h-16 mb-4" />
                <h3 className="text-xl font-semibold text-gray-700 mb-2">Start a conversation</h3>
                <p className="text-sm text-gray-600 mb-4">Ask me anything about the documents in this project.</p>
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                  <p className="text-xs text-gray-600">💡 Try asking about specific topics, concepts, or request summaries</p>
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              {messages.map((msg, idx) => (
                <div
                  key={idx}
                  className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`max-w-2xl px-4 py-3 rounded-lg shadow-sm ${
                      msg.role === 'user'
                        ? 'bg-slate-700 text-white'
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
                <div className="flex flex-col justify-start gap-2">
                  <div className="bg-white border border-gray-200 text-gray-900 px-4 py-3 rounded-lg shadow-sm">
                    <div className="flex items-center gap-2">
                      <div className="flex gap-1">
                        <div className="w-2 h-2 bg-slate-600 rounded-full animate-bounce"></div>
                        <div className="w-2 h-2 bg-slate-600 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                        <div className="w-2 h-2 bg-slate-600 rounded-full animate-bounce" style={{ animationDelay: '0.4s' }}></div>
                      </div>
                      <span className="text-sm text-gray-600">AI is thinking...</span>
                    </div>
                  </div>
                  {elapsedTime > 0 && (
                    <div className="text-xs text-gray-500 ml-3 flex items-center gap-2">
                      <div className="w-1.5 h-1.5 bg-slate-600 rounded-full animate-pulse"></div>
                      <span>Processing... <span className="font-semibold">{elapsedTime}s</span></span>
                      {elapsedTime > 30 && <span className="text-slate-600">(This may take up to 2 minutes)</span>}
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
          <div className="mx-6 mb-3 px-4 py-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
            <div className="flex items-center gap-2">
              <span className="text-lg">⚠️</span>
              <span>{error}</span>
            </div>
          </div>
        )}

        {/* Input Area */}
        <div className="border-t border-gray-200 bg-white p-4 rounded-b-lg">
          <form onSubmit={handleSendMessage} className="flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a question..."
              disabled={isLoading}
              className="flex-1 px-4 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-slate-500 focus:border-slate-500 outline-none disabled:opacity-50 text-sm text-gray-900 placeholder-gray-400"
            />
            <button
              type="submit"
              disabled={isLoading || !input.trim()}
              className="bg-slate-700 text-white px-4 py-2.5 rounded-lg hover:bg-slate-800 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
              title="Send message"
            >
              <FontAwesomeIcon icon={faPaperPlane} className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
