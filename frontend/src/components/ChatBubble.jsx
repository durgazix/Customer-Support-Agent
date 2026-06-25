import { Bot, User } from 'lucide-react'

export default function ChatBubble({ message, isAgent, timestamp }) {
  return (
    <div className={`flex gap-3 ${isAgent ? '' : 'flex-row-reverse'}`}>
      <div
        className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center ${
          isAgent ? 'bg-accent/20 text-accent-light' : 'bg-slate-700 text-slate-300'
        }`}
      >
        {isAgent ? <Bot className="w-4 h-4" /> : <User className="w-4 h-4" />}
      </div>
      <div className={`max-w-[75%] ${isAgent ? '' : 'text-right'}`}>
        <div
          className={`inline-block px-4 py-2.5 rounded-2xl text-sm leading-relaxed ${
            isAgent
              ? 'bg-slate-800/80 border border-slate-700 rounded-tl-sm text-slate-200'
              : 'bg-accent/20 border border-accent/30 rounded-tr-sm text-slate-100'
          }`}
        >
          {message}
        </div>
        {timestamp && (
          <p className="text-xs text-slate-500 mt-1 px-1">
            {new Date(timestamp).toLocaleTimeString()}
          </p>
        )}
      </div>
    </div>
  )
}

export function TypingIndicator() {
  return (
    <div className="flex gap-3">
      <div className="w-8 h-8 rounded-full bg-accent/20 flex items-center justify-center">
        <Bot className="w-4 h-4 text-accent-light" />
      </div>
      <div className="bg-slate-800/80 border border-slate-700 px-4 py-3 rounded-2xl rounded-tl-sm flex gap-1">
        {[0, 1, 2].map((i) => (
          <span
            key={i}
            className="w-2 h-2 bg-slate-400 rounded-full animate-bounce-dot"
            style={{ animationDelay: `${i * 0.16}s` }}
          />
        ))}
      </div>
    </div>
  )
}
